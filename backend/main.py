import json
import re
import secrets
from contextlib import asynccontextmanager
from typing import Optional
from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from groq import Groq
from sqlalchemy.orm import Session
from backend.agent import clear_chat_history, get_chat_history, run_agent_turn
from backend.auth import (
    create_access_token,
    get_current_user,
    hash_password,
    parse_user_allergens,
    serialize_user,
    verify_password,
)
from backend.cart_service import (
    add_to_cart,
    clear_cart,
    remove_from_cart,
    update_cart_quantity,
    view_cart,
)
from backend.config import CITY_DEFAULT_COORDS, CORS_ORIGINS, EVAL_API_KEY, GROQ_API_KEY, GROQ_MODEL
from backend.database import Base, SessionLocal, engine, ensure_schema_updates, get_db
from backend.guardrails import VALID_DIETS, normalize_allergen_list, normalize_diet
from backend.mcp_server import create_authenticated_mcp_app, mcp
from backend.models import User
from backend.order_service import (
    advance_order_status,
    cancel_order,
    list_orders,
    place_order,
    preview_order,
    track_order,
)
from backend.restaurant_service import get_menu, get_restaurant_by_id, search_restaurants
from backend.schemas import (
    CartAddRequest,
    CartUpdateRequest,
    ChatRequest,
    ChatResponse,
    EvalTokenRequest,
    LoginRequest,
    OrderPlaceRequest,
    OrderPreviewRequest,
    ProfileUpdateRequest,
    RegisterRequest,
    TokenResponse,
)
from backend.seed import seed_database


def merge_allergens(allergens_list, other_allergens_text: Optional[str] = None) -> list:
    combined = list(allergens_list or [])
    if other_allergens_text:
        parts = re.split(r"[,;\n]+", other_allergens_text)
        combined.extend(part.strip() for part in parts if part.strip())
    return normalize_allergen_list(combined)


_db_initialized = False


def init_database():
    global _db_initialized
    if _db_initialized:
        return
    Base.metadata.create_all(bind=engine)
    ensure_schema_updates(engine)
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()
    _db_initialized = True


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_database()
    async with mcp.session_manager.run():
        yield


app = FastAPI(title="Twiggy Genie API", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    return {
        "status": "ok",
        "service": "Twiggy Genie API",
        "groq_configured": bool(GROQ_API_KEY),
        "groq_model": GROQ_MODEL,
    }


@app.post("/api/auth/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if "@" not in email or "." not in email:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=400, detail="An account with this email already exists.")
    diet = normalize_diet(payload.diet)
    if diet not in VALID_DIETS:
        raise HTTPException(status_code=400, detail="Diet must be one of: veg, egg, nonveg, jain.")
    allergens = merge_allergens(payload.allergens, payload.other_allergens)
    city = payload.city.strip()
    lat = payload.lat
    lng = payload.lng
    if (lat is None or lng is None) and city in CITY_DEFAULT_COORDS:
        lat, lng = CITY_DEFAULT_COORDS[city]
    user = User(
        name=payload.name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
        city=city,
        delivery_address=payload.delivery_address.strip() or f"City Center, {city}",
        lat=lat,
        lng=lng,
        diet=diet,
        allergens=json.dumps(allergens),
        default_budget=payload.default_budget,
        is_eval=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@app.post("/api/auth/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    token = create_access_token(user.id)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@app.get("/api/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    return serialize_user(current_user)


@app.put("/api/auth/me")
def update_me(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.name is not None:
        current_user.name = payload.name.strip()
    if payload.city is not None:
        current_user.city = payload.city.strip()
        if payload.lat is None and payload.lng is None and current_user.city in CITY_DEFAULT_COORDS:
            current_user.lat, current_user.lng = CITY_DEFAULT_COORDS[current_user.city]
    if payload.delivery_address is not None:
        current_user.delivery_address = payload.delivery_address.strip()
    if payload.lat is not None:
        current_user.lat = payload.lat
    if payload.lng is not None:
        current_user.lng = payload.lng
    if payload.diet is not None:
        current_user.diet = normalize_diet(payload.diet)
    if payload.allergens is not None or payload.other_allergens is not None:
        base_allergens = payload.allergens if payload.allergens is not None else parse_user_allergens(current_user.allergens)
        current_user.allergens = json.dumps(merge_allergens(base_allergens, payload.other_allergens))
    if payload.default_budget is not None:
        current_user.default_budget = payload.default_budget
    db.commit()
    db.refresh(current_user)
    return serialize_user(current_user)


@app.post("/api/eval/token", response_model=TokenResponse)
def issue_eval_token(
    payload: EvalTokenRequest,
    x_eval_key: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    if payload.email and payload.password:
        user = db.query(User).filter(User.email == payload.email.strip().lower()).first()
        if not user or not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials.")
        token = create_access_token(user.id)
        return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}

    if EVAL_API_KEY and x_eval_key != EVAL_API_KEY:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid X-Eval-Key header.")

    city = payload.city.strip() or "Bengaluru"
    diet = normalize_diet(payload.diet)
    allergens = sorted(normalize_allergen_list(payload.allergens))
    slug = f"{city.lower().replace(' ', '_')}_{diet}_{'_'.join(allergens) or 'none'}"
    eval_email = f"eval_{slug}@eval.twiggy.local"
    lat = payload.lat
    lng = payload.lng
    if (lat is None or lng is None) and city in CITY_DEFAULT_COORDS:
        lat, lng = CITY_DEFAULT_COORDS[city]
    address = (payload.delivery_address or f"Eval Hub, {city}").strip()

    user = db.query(User).filter(User.email == eval_email).first()
    if not user:
        user = User(
            name=payload.name.strip() or "Eval User",
            email=eval_email,
            password_hash=hash_password(secrets.token_urlsafe(24)),
            city=city,
            delivery_address=address,
            lat=lat,
            lng=lng,
            diet=diet,
            allergens=json.dumps(allergens),
            is_eval=True,
        )
        db.add(user)
    else:
        user.city = city
        user.delivery_address = address
        user.lat = lat
        user.lng = lng
        user.diet = diet
        user.allergens = json.dumps(allergens)
    db.commit()
    db.refresh(user)
    token = create_access_token(user.id)
    return {"access_token": token, "token_type": "bearer", "user": serialize_user(user)}


@app.get("/api/restaurants")
def api_search_restaurants(
    query: Optional[str] = None,
    city: Optional[str] = None,
    cuisine: Optional[str] = None,
    min_rating: Optional[float] = Query(default=None, ge=0, le=5),
    price_band: Optional[int] = Query(default=None, ge=1, le=4),
    is_open: bool = False,
    limit: int = Query(default=120, ge=1, le=150),
    db: Session = Depends(get_db),
):
    return search_restaurants(
        db=db,
        query=query,
        city=city,
        cuisine=cuisine,
        min_rating=min_rating,
        price_band=price_band,
        only_open=is_open,
        limit=limit,
    )


@app.get("/api/restaurants/{restaurant_id}")
def api_get_restaurant(restaurant_id: str, db: Session = Depends(get_db)):
    restaurant = get_restaurant_by_id(db, restaurant_id)
    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found.")
    return restaurant


@app.get("/api/restaurants/{restaurant_id}/menu")
def api_get_menu(
    restaurant_id: str,
    safe_only: bool = False,
    max_price: Optional[float] = Query(default=None, gt=0),
    min_spice: Optional[int] = Query(default=None, ge=0, le=5),
    max_spice: Optional[int] = Query(default=None, ge=0, le=5),
    max_delivery_minutes: Optional[int] = Query(default=None, gt=0),
    query: Optional[str] = None,
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    from backend.auth import get_user_by_token

    user = None
    if authorization and authorization.lower().startswith("bearer "):
        user = get_user_by_token(db, authorization[7:].strip())
    result = get_menu(
        db=db,
        restaurant_id=restaurant_id,
        user_diet=user.diet if user else "nonveg",
        user_allergens=parse_user_allergens(user.allergens) if user else [],
        user_lat=user.lat if user else None,
        user_lng=user.lng if user else None,
        max_price=max_price,
        min_spice=min_spice,
        max_spice=max_spice,
        max_delivery_minutes=max_delivery_minutes,
        query=query,
        safe_only=safe_only and user is not None,
    )
    if "error" in result and not result.get("restaurant"):
        raise HTTPException(status_code=404, detail=result["error"])
    return result


@app.get("/api/cart")
def api_view_cart(
    max_budget: Optional[float] = Query(default=None, gt=0),
    max_delivery_minutes: Optional[int] = Query(default=None, gt=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return view_cart(db, current_user, max_budget=max_budget, max_delivery_minutes=max_delivery_minutes)


@app.post("/api/cart/items")
def api_add_cart_item(
    payload: CartAddRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = add_to_cart(
        db=db,
        user=current_user,
        dish_id=payload.dish_id,
        quantity=payload.quantity,
        max_budget=payload.max_budget,
        max_delivery_minutes=payload.max_delivery_minutes,
    )
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error", "Could not add item."))
    return result


@app.put("/api/cart/items/{dish_id}")
def api_update_cart_item(
    dish_id: str,
    payload: CartUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = update_cart_quantity(db, current_user, dish_id, payload.quantity)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error", "Could not update item."))
    return result


@app.delete("/api/cart/items/{dish_id}")
def api_remove_cart_item(
    dish_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = remove_from_cart(db, current_user, dish_id)
    if not result.get("ok"):
        raise HTTPException(status_code=404, detail=result.get("error", "Item not found in cart."))
    return result


@app.delete("/api/cart")
def api_clear_cart(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return clear_cart(db, current_user)


@app.post("/api/orders/preview")
def api_preview_order(
    payload: OrderPreviewRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = preview_order(
        db=db,
        user=current_user,
        max_budget=payload.max_budget,
        max_delivery_minutes=payload.max_delivery_minutes,
        delivery_address=payload.delivery_address,
    )
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error", "Could not preview order."))
    return result


@app.post("/api/orders/place")
def api_place_order(
    payload: OrderPlaceRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = place_order(
        db=db,
        user=current_user,
        confirmation_token=payload.confirmation_token,
        is_confirmed=payload.is_confirmed,
        high_value_confirmed=payload.high_value_confirmed,
        max_budget=payload.max_budget,
        max_delivery_minutes=payload.max_delivery_minutes,
    )
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error", "Could not place order."))
    return result


@app.get("/api/orders")
def api_list_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"orders": list_orders(db, current_user)}


@app.get("/api/orders/{order_id}")
def api_track_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = track_order(db, current_user, order_id)
    if not result.get("ok"):
        raise HTTPException(status_code=404, detail=result.get("error", "Order not found."))
    return result


@app.post("/api/orders/{order_id}/cancel")
def api_cancel_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = cancel_order(db, current_user, order_id)
    if not result.get("ok"):
        error_msg = result.get("error", "Could not cancel order.")
        status_code = 404 if "not found" in error_msg.lower() else 400
        raise HTTPException(status_code=status_code, detail=error_msg)
    return result


@app.post("/api/orders/{order_id}/advance")
def api_advance_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    result = advance_order_status(db, current_user, order_id)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error", "Could not advance order."))
    return result


@app.post("/api/chat", response_model=ChatResponse)
def api_chat(
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return run_agent_turn(db, current_user, payload.user_message)


@app.get("/api/chat/history")
def api_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return {"messages": get_chat_history(db, current_user.id)}


@app.delete("/api/chat/history")
def api_clear_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    clear_chat_history(db, current_user.id)
    return {"ok": True, "message": "Conversation cleared."}


@app.post("/api/voice/transcribe")
async def api_transcribe_voice(
    audio: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
):
    if not GROQ_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Voice transcription is currently unavailable. Please use text chat.",
        )
    raw_bytes = await audio.read()
    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Empty audio recording received.")
    if len(raw_bytes) > 10 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Audio file exceeds the 10 MB limit.")
    filename = audio.filename or "recording.webm"
    try:
        client = Groq(api_key=GROQ_API_KEY, timeout=30.0)
        transcription = client.audio.transcriptions.create(
            file=(filename, raw_bytes),
            model="whisper-large-v3-turbo",
            language="en",
            response_format="json",
        )
        transcript_text = (getattr(transcription, "text", "") or "").strip()
        if not transcript_text:
            raise HTTPException(status_code=422, detail="Could not detect clear speech. Please try again.")
        return {"transcript": transcript_text}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Voice transcription failed. You can continue using text chat.",
        )


app.mount("/mcp", create_authenticated_mcp_app())
