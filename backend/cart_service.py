from typing import Optional
from sqlalchemy.orm import Session
from backend.auth import parse_user_allergens
from backend.guardrails import (
    calculate_delivery_eta,
    check_allergen_safety,
    check_diet_compatibility,
    validate_dish_for_user,
)
from backend.models import CartItem, Dish, OrderPreview, Restaurant, User


def invalidate_user_previews(db: Session, user_id: int) -> None:
    db.query(OrderPreview).filter(
        OrderPreview.user_id == user_id,
        OrderPreview.used.is_(False),
        OrderPreview.invalidated.is_(False),
    ).update({"invalidated": True}, synchronize_session=False)


def get_cart_items_for_user(db: Session, user_id: int):
    return (
        db.query(CartItem)
        .filter(CartItem.user_id == user_id)
        .order_by(CartItem.id.asc())
        .all()
    )


def view_cart(
    db: Session,
    user: User,
    max_budget: Optional[float] = None,
    max_delivery_minutes: Optional[int] = None,
) -> dict:
    cart_items = get_cart_items_for_user(db, user.id)
    user_allergens = parse_user_allergens(user.allergens)
    if not cart_items:
        return {
            "items": [],
            "restaurant": None,
            "item_count": 0,
            "total_price": 0.0,
            "estimated_delivery_minutes": None,
            "estimated_distance_km": None,
            "eta_is_estimate": True,
            "eta_error": None,
            "warnings": [],
            "budget_ok": True,
            "eta_ok": True,
        }

    restaurant = db.query(Restaurant).filter(Restaurant.id == cart_items[0].restaurant_id).first()
    items_out = []
    warnings = []
    prep_list = []
    total_price = 0.0
    total_qty = 0

    for row in cart_items:
        dish = row.dish
        line_total = round(float(dish.price) * int(row.quantity), 2)
        total_price += line_total
        total_qty += int(row.quantity)
        for _ in range(min(row.quantity, 10)):
            prep_list.append(int(dish.prep_minutes))
        diet_ok, diet_note = check_diet_compatibility(dish.veg_type, dish.jain_friendly, user.diet)
        allergen_ok, parsed_allergens, allergen_note = check_allergen_safety(dish.allergens, user_allergens)
        if not diet_ok:
            warnings.append(f"{dish.name}: {diet_note}")
        if not allergen_ok:
            warnings.append(f"{dish.name}: {allergen_note}")
        if not dish.is_available:
            warnings.append(f"{dish.name} is currently unavailable.")
        items_out.append(
            {
                "dish_id": dish.id,
                "name": dish.name,
                "restaurant_id": row.restaurant_id,
                "unit_price": float(dish.price),
                "quantity": row.quantity,
                "line_total": line_total,
                "veg_type": dish.veg_type,
                "jain_friendly": dish.jain_friendly,
                "spice_level": dish.spice_level,
                "allergens": parsed_allergens if dish.allergens is not None else None,
                "prep_minutes": dish.prep_minutes,
                "diet_ok": diet_ok,
                "allergen_ok": allergen_ok,
                "warning": None if (diet_ok and allergen_ok) else f"{diet_note}; {allergen_note}",
            }
        )

    total_price = round(total_price, 2)
    if restaurant and not restaurant.is_open:
        warnings.append(f"{restaurant.name} is currently closed and not accepting orders.")

    eta_info = calculate_delivery_eta(
        prep_list,
        restaurant.lat if restaurant else None,
        restaurant.lng if restaurant else None,
        user.lat,
        user.lng,
    )
    effective_budget = max_budget if max_budget is not None else user.default_budget
    budget_ok = True
    if effective_budget is not None and total_price > float(effective_budget):
        budget_ok = False
        warnings.append(f"Total Rs {total_price:.0f} exceeds budget of Rs {float(effective_budget):.0f}.")

    eta_ok = True
    if max_delivery_minutes is not None:
        if eta_info["eta_minutes"] is None or eta_info["eta_minutes"] > int(max_delivery_minutes):
            eta_ok = False
            warnings.append(
                f"Estimated delivery time exceeds {int(max_delivery_minutes)} minutes."
            )

    return {
        "items": items_out,
        "restaurant": {
            "id": restaurant.id,
            "name": restaurant.name,
            "city": restaurant.city,
            "cuisine": restaurant.cuisine,
            "is_open": restaurant.is_open,
        }
        if restaurant
        else None,
        "item_count": total_qty,
        "total_price": total_price,
        "estimated_delivery_minutes": eta_info["eta_minutes"],
        "estimated_distance_km": eta_info["distance_km"],
        "prep_minutes": eta_info["prep_minutes"],
        "travel_minutes": eta_info["travel_minutes"],
        "assumed_speed_kmph": eta_info["assumed_speed_kmph"],
        "eta_is_estimate": True,
        "eta_error": eta_info["error"],
        "warnings": warnings,
        "budget_ok": budget_ok,
        "eta_ok": eta_ok,
    }


def add_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1,
    max_budget: Optional[float] = None,
    max_delivery_minutes: Optional[int] = None,
) -> dict:
    clean_dish_id = dish_id.strip().upper()
    if quantity is None or int(quantity) < 1 or int(quantity) > 50:
        return {"ok": False, "error": "Quantity must be between 1 and 50."}

    dish = db.query(Dish).filter(Dish.id == clean_dish_id).first()
    if not dish:
        return {"ok": False, "error": f"Dish '{dish_id}' not found."}

    restaurant = db.query(Restaurant).filter(Restaurant.id == dish.restaurant_id).first()
    cart_items = get_cart_items_for_user(db, user.id)
    if cart_items and cart_items[0].restaurant_id != dish.restaurant_id:
        existing_rest = db.query(Restaurant).filter(Restaurant.id == cart_items[0].restaurant_id).first()
        rest_label = existing_rest.name if existing_rest else cart_items[0].restaurant_id
        return {
            "ok": False,
            "error": f"Your cart already has items from {rest_label}. Clear the cart before ordering from another restaurant.",
        }

    existing_item = next((item for item in cart_items if item.dish_id == dish.id), None)
    new_quantity = int(quantity) + (existing_item.quantity if existing_item else 0)
    other_total = sum(float(item.dish.price) * item.quantity for item in cart_items if item.dish_id != dish.id)
    user_allergens = parse_user_allergens(user.allergens)
    effective_budget = max_budget if max_budget is not None else user.default_budget

    validation = validate_dish_for_user(
        dish=dish,
        restaurant=restaurant,
        user_diet=user.diet,
        user_allergens=user_allergens,
        user_lat=user.lat,
        user_lng=user.lng,
        max_budget=effective_budget,
        max_delivery_minutes=max_delivery_minutes,
        quantity=new_quantity,
        existing_total=other_total,
    )
    if not validation["valid"]:
        return {
            "ok": False,
            "error": " ".join(validation["reasons"]),
            "reasons": validation["reasons"],
        }

    if existing_item:
        existing_item.quantity = new_quantity
    else:
        db.add(
            CartItem(
                user_id=user.id,
                restaurant_id=dish.restaurant_id,
                dish_id=dish.id,
                quantity=new_quantity,
            )
        )
    invalidate_user_previews(db, user.id)
    db.commit()
    return {
        "ok": True,
        "message": f"Added {quantity} x {dish.name} to your cart.",
        "cart": view_cart(db, user, max_budget=effective_budget, max_delivery_minutes=max_delivery_minutes),
    }


def update_cart_quantity(db: Session, user: User, dish_id: str, quantity: int) -> dict:
    clean_dish_id = dish_id.strip().upper()
    if quantity is None or int(quantity) < 1 or int(quantity) > 50:
        return {"ok": False, "error": "Quantity must be between 1 and 50."}

    item = (
        db.query(CartItem)
        .filter(CartItem.user_id == user.id, CartItem.dish_id == clean_dish_id)
        .first()
    )
    if not item:
        return {"ok": False, "error": f"Dish '{dish_id}' is not in your cart."}

    cart_items = get_cart_items_for_user(db, user.id)
    other_total = sum(float(row.dish.price) * row.quantity for row in cart_items if row.dish_id != item.dish_id)
    restaurant = db.query(Restaurant).filter(Restaurant.id == item.restaurant_id).first()
    user_allergens = parse_user_allergens(user.allergens)
    validation = validate_dish_for_user(
        dish=item.dish,
        restaurant=restaurant,
        user_diet=user.diet,
        user_allergens=user_allergens,
        user_lat=user.lat,
        user_lng=user.lng,
        max_budget=user.default_budget,
        quantity=int(quantity),
        existing_total=other_total,
    )
    if not validation["valid"]:
        return {"ok": False, "error": " ".join(validation["reasons"]), "reasons": validation["reasons"]}

    item.quantity = int(quantity)
    invalidate_user_previews(db, user.id)
    db.commit()
    return {"ok": True, "message": f"Updated {item.dish.name} quantity to {quantity}.", "cart": view_cart(db, user)}


def remove_from_cart(db: Session, user: User, dish_id: str) -> dict:
    clean_dish_id = dish_id.strip().upper()
    item = (
        db.query(CartItem)
        .filter(CartItem.user_id == user.id, CartItem.dish_id == clean_dish_id)
        .first()
    )
    if not item:
        return {"ok": False, "error": f"Dish '{dish_id}' is not in your cart."}
    name = item.dish.name
    db.delete(item)
    invalidate_user_previews(db, user.id)
    db.commit()
    return {"ok": True, "message": f"Removed {name} from your cart.", "cart": view_cart(db, user)}


def clear_cart(db: Session, user: User) -> dict:
    db.query(CartItem).filter(CartItem.user_id == user.id).delete()
    invalidate_user_previews(db, user.id)
    db.commit()
    return {"ok": True, "message": "Cart cleared.", "cart": view_cart(db, user)}
