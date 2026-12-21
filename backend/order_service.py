import secrets
from datetime import datetime, timedelta, timezone
from typing import List, Optional
from sqlalchemy.orm import Session
from backend.auth import parse_user_allergens
from backend.cart_service import get_cart_items_for_user, invalidate_user_previews
from backend.config import CONFIRMATION_TOKEN_TTL_MINUTES, HIGH_VALUE_THRESHOLD
from backend.guardrails import (
    compute_cart_signature,
    detect_prompt_injection,
    validate_cart_for_order,
)
from backend.models import CartItem, Order, OrderItem, OrderPreview, Restaurant, User


def utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def compute_simulated_status(order: Order) -> str:
    if order.status == "Cancelled" or order.status == "Delivered":
        return order.status
    elapsed_minutes = (utc_now() - order.created_at).total_seconds() / 60.0
    if elapsed_minutes >= 25 and order.status != "Delivered":
        return "Delivered"
    if elapsed_minutes >= 12 and order.status in ("Confirmed", "Preparing"):
        return "Out for delivery"
    if elapsed_minutes >= 3 and order.status == "Confirmed":
        return "Preparing"
    return order.status


def build_timeline(status: str) -> List[dict]:
    steps = ["Confirmed", "Preparing", "Out for delivery", "Delivered"]
    if status == "Cancelled":
        return [
            {"step": "Confirmed", "completed": True, "current": False},
            {"step": "Cancelled", "completed": True, "current": True},
        ]
    current_index = steps.index(status) if status in steps else 0
    return [
        {
            "step": step,
            "completed": idx <= current_index,
            "current": idx == current_index,
        }
        for idx, step in enumerate(steps)
    ]


def serialize_order(order: Order, restaurant: Optional[Restaurant] = None) -> dict:
    rest = restaurant or order.restaurant
    items = [
        {
            "dish_id": item.dish_id,
            "dish_name": item.dish_name,
            "unit_price": float(item.unit_price),
            "quantity": item.quantity,
            "line_total": round(float(item.unit_price) * int(item.quantity), 2),
        }
        for item in order.items
    ]
    return {
        "order_id": order.id,
        "restaurant_id": order.restaurant_id,
        "restaurant_name": rest.name if rest else order.restaurant_id,
        "status": order.status,
        "items": items,
        "total_price": float(order.total_price),
        "delivery_eta_minutes": order.delivery_eta_minutes,
        "distance_km": order.distance_km,
        "eta_is_estimate": True,
        "delivery_address": order.delivery_address,
        "can_cancel": order.status in ("Confirmed", "Preparing"),
        "timeline": build_timeline(order.status),
        "created_at": order.created_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
    }


def preview_order(
    db: Session,
    user: User,
    max_budget: Optional[float] = None,
    max_delivery_minutes: Optional[int] = None,
    delivery_address: Optional[str] = None,
) -> dict:
    cart_items = get_cart_items_for_user(db, user.id)
    if not cart_items:
        return {"ok": False, "error": "Your cart is empty. Add a dish before previewing an order."}

    restaurant = db.query(Restaurant).filter(Restaurant.id == cart_items[0].restaurant_id).first()
    if not restaurant:
        return {"ok": False, "error": "Restaurant not found."}

    address = (delivery_address or user.delivery_address or "").strip()
    if delivery_address and detect_prompt_injection(delivery_address):
        return {"ok": False, "error": "Invalid delivery address detected."}
    if not address:
        return {"ok": False, "error": "Delivery address is missing. Please update your profile with a delivery address."}

    user_allergens = parse_user_allergens(user.allergens)
    effective_budget = max_budget if max_budget is not None else user.default_budget
    validation = validate_cart_for_order(
        cart_items=cart_items,
        restaurant=restaurant,
        user=user,
        user_allergens=user_allergens,
        max_budget=effective_budget,
        max_delivery_minutes=max_delivery_minutes,
    )
    if not validation["valid"]:
        return {
            "ok": False,
            "error": " ".join(validation["reasons"]),
            "reasons": validation["reasons"],
        }

    invalidate_user_previews(db, user.id)
    token = f"CONF-{secrets.token_urlsafe(16)}"
    signature = compute_cart_signature(user.id, restaurant.id, cart_items, address)
    expires_at = utc_now() + timedelta(minutes=CONFIRMATION_TOKEN_TTL_MINUTES)

    preview_record = OrderPreview(
        token=token,
        user_id=user.id,
        restaurant_id=restaurant.id,
        cart_signature=signature,
        total_price=validation["total_price"],
        delivery_eta_minutes=validation["eta"]["eta_minutes"],
        distance_km=validation["eta"]["distance_km"],
        delivery_address=address,
        diet_status=validation["diet_status"],
        requires_high_value_confirm=validation["requires_high_value_confirm"],
        invalidated=False,
        used=False,
        expires_at=expires_at,
    )
    db.add(preview_record)
    db.commit()

    items_summary = [
        {
            "dish_id": item.dish_id,
            "dish_name": item.dish.name,
            "quantity": item.quantity,
            "unit_price": float(item.dish.price),
            "line_total": round(float(item.dish.price) * item.quantity, 2),
        }
        for item in cart_items
    ]
    return {
        "ok": True,
        "confirmation_token": token,
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "items": items_summary,
        "total_price": validation["total_price"],
        "estimated_delivery_minutes": validation["eta"]["eta_minutes"],
        "distance_km": validation["eta"]["distance_km"],
        "eta_is_estimate": True,
        "delivery_address": address,
        "diet_status": validation["diet_status"],
        "requires_high_value_confirm": validation["requires_high_value_confirm"],
        "high_value_threshold": HIGH_VALUE_THRESHOLD,
        "warnings": validation["warnings"],
        "expires_at": expires_at.isoformat(),
        "message": "Please review this summary and explicitly confirm to place your order.",
    }


def place_order(
    db: Session,
    user: User,
    confirmation_token: str,
    is_confirmed: bool = False,
    high_value_confirmed: bool = False,
    max_budget: Optional[float] = None,
    max_delivery_minutes: Optional[int] = None,
) -> dict:
    if not is_confirmed:
        return {
            "ok": False,
            "error": "Explicit user confirmation is required before placing an order.",
        }
    token_value = (confirmation_token or "").strip()
    if not token_value:
        return {
            "ok": False,
            "error": "A valid confirmation_token from preview_order is required.",
        }

    preview_record = db.query(OrderPreview).filter(OrderPreview.token == token_value).first()
    if not preview_record or preview_record.user_id != user.id:
        return {"ok": False, "error": "Invalid confirmation token for this user."}

    if preview_record.used:
        return {
            "ok": False,
            "error": f"This confirmation token has already been used for order {preview_record.order_id}. Duplicate orders are prevented.",
            "existing_order_id": preview_record.order_id,
        }
    if preview_record.invalidated:
        return {
            "ok": False,
            "error": "Your cart changed after the preview was created. Please preview your order again.",
        }
    if preview_record.expires_at < utc_now():
        return {
            "ok": False,
            "error": "Order confirmation token expired. Please preview your order again.",
        }

    cart_items = get_cart_items_for_user(db, user.id)
    if not cart_items:
        return {"ok": False, "error": "Your cart is empty."}

    restaurant = db.query(Restaurant).filter(Restaurant.id == cart_items[0].restaurant_id).first()
    signature = compute_cart_signature(user.id, cart_items[0].restaurant_id, cart_items, preview_record.delivery_address)
    if signature != preview_record.cart_signature:
        preview_record.invalidated = True
        db.commit()
        return {
            "ok": False,
            "error": "Cart contents changed since order preview. Please preview again before confirming.",
        }

    user_allergens = parse_user_allergens(user.allergens)
    effective_budget = max_budget if max_budget is not None else user.default_budget
    validation = validate_cart_for_order(
        cart_items=cart_items,
        restaurant=restaurant,
        user=user,
        user_allergens=user_allergens,
        max_budget=effective_budget,
        max_delivery_minutes=max_delivery_minutes,
    )
    if not validation["valid"]:
        return {
            "ok": False,
            "error": " ".join(validation["reasons"]),
            "reasons": validation["reasons"],
        }

    if validation["requires_high_value_confirm"] and not high_value_confirmed:
        return {
            "ok": False,
            "error": f"Order total Rs {validation['total_price']:.0f} exceeds Rs {HIGH_VALUE_THRESHOLD}. Please confirm this high-value order again.",
            "requires_high_value_confirm": True,
        }

    order_id = f"ORD-{secrets.token_hex(4).upper()}"
    now = utc_now()
    order = Order(
        id=order_id,
        user_id=user.id,
        restaurant_id=restaurant.id,
        status="Confirmed",
        total_price=validation["total_price"],
        delivery_eta_minutes=validation["eta"]["eta_minutes"],
        distance_km=validation["eta"]["distance_km"],
        delivery_address=preview_record.delivery_address,
        confirmation_token=token_value,
        created_at=now,
        updated_at=now,
    )
    db.add(order)
    db.flush()

    for item in cart_items:
        db.add(
            OrderItem(
                order_id=order.id,
                dish_id=item.dish_id,
                dish_name=item.dish.name,
                unit_price=float(item.dish.price),
                quantity=int(item.quantity),
            )
        )

    preview_record.used = True
    preview_record.order_id = order.id
    db.query(CartItem).filter(CartItem.user_id == user.id).delete()
    db.commit()
    db.refresh(order)

    return {
        "ok": True,
        "message": f"Order {order.id} has been placed successfully!",
        "order": serialize_order(order, restaurant),
    }


def track_order(db: Session, user: User, order_id: str) -> dict:
    clean_id = order_id.strip().upper()
    order = db.query(Order).filter(Order.id == clean_id, Order.user_id == user.id).first()
    if not order:
        return {"ok": False, "error": f"Order '{order_id}' not found for your account."}
    new_status = compute_simulated_status(order)
    if new_status != order.status:
        order.status = new_status
        order.updated_at = utc_now()
        db.commit()
        db.refresh(order)
    return {"ok": True, "order": serialize_order(order)}


def advance_order_status(db: Session, user: User, order_id: str) -> dict:
    clean_id = order_id.strip().upper()
    order = db.query(Order).filter(Order.id == clean_id, Order.user_id == user.id).first()
    if not order:
        return {"ok": False, "error": f"Order '{order_id}' not found for your account."}
    if order.status == "Cancelled":
        return {"ok": False, "error": "Cancelled orders cannot advance."}
    flow = ["Confirmed", "Preparing", "Out for delivery", "Delivered"]
    if order.status == "Delivered":
        return {"ok": True, "order": serialize_order(order), "message": "Order is already delivered."}
    idx = flow.index(order.status) if order.status in flow else 0
    order.status = flow[min(idx + 1, len(flow) - 1)]
    order.updated_at = utc_now()
    db.commit()
    db.refresh(order)
    return {"ok": True, "order": serialize_order(order), "message": f"Order status updated to {order.status}."}


def cancel_order(db: Session, user: User, order_id: str) -> dict:
    clean_id = order_id.strip().upper()
    order = db.query(Order).filter(Order.id == clean_id, Order.user_id == user.id).first()
    if not order:
        return {"ok": False, "error": f"Order '{order_id}' not found for your account."}
    if order.status == "Cancelled":
        return {"ok": False, "error": f"Order {order.id} is already cancelled."}
    if order.status not in ("Confirmed", "Preparing"):
        return {
            "ok": False,
            "error": f"Order {order.id} cannot be cancelled because it is already '{order.status}'.",
        }
    order.status = "Cancelled"
    order.updated_at = utc_now()
    db.commit()
    db.refresh(order)
    return {"ok": True, "message": f"Order {order.id} has been cancelled.", "order": serialize_order(order)}


def list_orders(db: Session, user: User) -> list:
    orders = (
        db.query(Order)
        .filter(Order.user_id == user.id)
        .order_by(Order.created_at.desc())
        .all()
    )
    changed = False
    for order in orders:
        new_status = compute_simulated_status(order)
        if new_status != order.status:
            order.status = new_status
            order.updated_at = utc_now()
            changed = True
    if changed:
        db.commit()
    return [serialize_order(order) for order in orders]
