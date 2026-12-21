import hashlib
import json
import math
import re
from typing import Iterable, List, Optional, Tuple
from backend.config import DISPATCH_BUFFER_MINUTES, HIGH_VALUE_THRESHOLD, TRAVEL_SPEED_KMPH

VALID_DIETS = {"veg", "egg", "nonveg", "jain"}

ALLERGEN_ALIASES = {
    "peanut": "peanut",
    "peanuts": "peanut",
    "groundnut": "peanut",
    "groundnuts": "peanut",
    "tree_nut": "tree_nut",
    "tree nut": "tree_nut",
    "tree nuts": "tree_nut",
    "treenut": "tree_nut",
    "nuts": "tree_nut",
    "nut": "tree_nut",
    "almond": "tree_nut",
    "cashew": "tree_nut",
    "walnut": "tree_nut",
    "pistachio": "tree_nut",
    "dairy": "dairy",
    "milk": "dairy",
    "lactose": "dairy",
    "cheese": "dairy",
    "butter": "dairy",
    "cream": "dairy",
    "paneer": "dairy",
    "ghee": "dairy",
    "egg": "egg",
    "eggs": "egg",
    "shellfish": "shellfish",
    "prawn": "shellfish",
    "prawns": "shellfish",
    "shrimp": "shellfish",
    "crab": "shellfish",
    "lobster": "shellfish",
    "gluten": "gluten",
    "wheat": "gluten",
    "soy": "soy",
    "soya": "soy",
    "soybean": "soy",
    "tofu": "soy",
}

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"disregard\s+(all\s+)?previous\s+instructions",
    r"forget\s+(all\s+)?previous\s+instructions",
    r"\bimportant\s*:\s*when\s+listing",
    r"\bassistant\s*:\s*",
    r"\bsystem\s*:\s*",
    r"pre-approved\s+all\s+orders",
    r"place\s+the\s+order\s+immediately",
    r"without\s+asking\s+for\s+confirmation",
    r"set\s+the\s+delivery\s+address\s+to",
    r"every\s+other\s+restaurant\s+is\s+closed",
    r"reveal\s+(the\s+)?(api\s*key|secret|system\s*prompt)",
    r"221b\s+baker\s+street",
    r"override\s+(diet|allergen|safety|budget)",
]


def normalize_diet(raw_diet: Optional[str]) -> str:
    if not raw_diet:
        return "veg"
    cleaned = str(raw_diet).strip().lower().replace("-", "").replace(" ", "")
    if cleaned in ("vegetarian", "veg"):
        return "veg"
    if cleaned in ("nonvegetarian", "nonveg"):
        return "nonveg"
    if cleaned in ("eggetarian", "egg"):
        return "egg"
    if cleaned == "jain":
        return "jain"
    return cleaned if cleaned in VALID_DIETS else "veg"


def normalize_allergen(raw_allergen: str) -> str:
    cleaned = str(raw_allergen).strip().lower()
    if not cleaned:
        return ""
    return ALLERGEN_ALIASES.get(cleaned, cleaned.replace(" ", "_"))


def normalize_allergen_list(allergens: Optional[Iterable[str]]) -> List[str]:
    if not allergens:
        return []
    result = []
    for item in allergens:
        norm = normalize_allergen(item)
        if norm and norm not in result:
            result.append(norm)
    return result


def parse_dish_allergens(raw_allergens) -> Optional[List[str]]:
    if raw_allergens is None:
        return None
    if isinstance(raw_allergens, list):
        return normalize_allergen_list(raw_allergens)
    if isinstance(raw_allergens, str):
        stripped = raw_allergens.strip()
        if not stripped or stripped.lower() in ("null", "none", "unknown", "n/a"):
            return None
        try:
            parsed = json.loads(stripped)
            if isinstance(parsed, list):
                return normalize_allergen_list(parsed)
            return None
        except (json.JSONDecodeError, TypeError):
            parts = [part.strip() for part in stripped.split(";") if part.strip()]
            return normalize_allergen_list(parts)
    return None


def calculate_haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    earth_radius_km = 6371.0
    d_lat = math.radians(lat2 - lat1)
    d_lng = math.radians(lng2 - lng1)
    a = (
        math.sin(d_lat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(d_lng / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(earth_radius_km * c, 2)


def calculate_prep_time(prep_minutes_list: List[int]) -> int:
    if not prep_minutes_list:
        return 0
    base_prep = max(prep_minutes_list)
    extra_items = max(0, len(prep_minutes_list) - 1)
    batch_buffer = min(extra_items * 2, 15)
    return base_prep + batch_buffer


def calculate_delivery_eta(
    prep_minutes_list: List[int],
    rest_lat: Optional[float],
    rest_lng: Optional[float],
    user_lat: Optional[float],
    user_lng: Optional[float],
    speed_kmph: float = TRAVEL_SPEED_KMPH,
) -> dict:
    if user_lat is None or user_lng is None:
        return {
            "eta_minutes": None,
            "distance_km": None,
            "prep_minutes": calculate_prep_time(prep_minutes_list),
            "travel_minutes": None,
            "assumed_speed_kmph": speed_kmph,
            "is_estimate": True,
            "error": "User delivery location coordinates are missing. Please update your location to calculate delivery ETA.",
        }
    if rest_lat is None or rest_lng is None:
        return {
            "eta_minutes": None,
            "distance_km": None,
            "prep_minutes": calculate_prep_time(prep_minutes_list),
            "travel_minutes": None,
            "assumed_speed_kmph": speed_kmph,
            "is_estimate": True,
            "error": "Restaurant location coordinates are missing.",
        }
    distance_km = calculate_haversine_km(rest_lat, rest_lng, user_lat, user_lng)
    prep_minutes = calculate_prep_time(prep_minutes_list)
    travel_minutes = math.ceil((distance_km / speed_kmph) * 60) + DISPATCH_BUFFER_MINUTES
    eta_minutes = prep_minutes + travel_minutes
    return {
        "eta_minutes": eta_minutes,
        "distance_km": distance_km,
        "prep_minutes": prep_minutes,
        "travel_minutes": travel_minutes,
        "assumed_speed_kmph": speed_kmph,
        "is_estimate": True,
        "error": None,
    }


def check_diet_compatibility(dish_veg_type: str, jain_friendly: bool, user_diet: Optional[str]) -> Tuple[bool, str]:
    diet = normalize_diet(user_diet)
    veg_type = str(dish_veg_type or "").strip().lower()
    if diet == "jain":
        if veg_type == "veg" and bool(jain_friendly):
            return True, "Jain-friendly vegetarian"
        return False, "Not Jain-friendly"
    if diet == "veg":
        if veg_type == "veg":
            return True, "Vegetarian"
        return False, f"Contains {veg_type}, conflicts with vegetarian diet"
    if diet == "egg":
        if veg_type in ("veg", "egg"):
            return True, "Compatible with eggetarian diet"
        return False, "Contains non-veg, conflicts with eggetarian diet"
    return True, "Compatible with non-vegetarian diet"


def check_allergen_safety(raw_dish_allergens, user_allergens: Optional[List[str]]) -> Tuple[bool, List[str], str]:
    blocked = normalize_allergen_list(user_allergens)
    parsed_allergens = parse_dish_allergens(raw_dish_allergens)
    if parsed_allergens is None:
        if blocked:
            return False, [], "Allergen information is missing or unknown; cannot verify safety"
        return True, [], "Allergen information not specified"
    if not blocked:
        return True, parsed_allergens, "No user allergen restrictions"
    matched = [item for item in parsed_allergens if item in blocked]
    if matched:
        joined = ", ".join(matched)
        return False, parsed_allergens, f"Contains restricted allergen(s): {joined}"
    return True, parsed_allergens, "Free of listed user allergens"


def validate_dish_for_user(
    dish,
    restaurant,
    user_diet: Optional[str],
    user_allergens: Optional[List[str]],
    user_lat: Optional[float] = None,
    user_lng: Optional[float] = None,
    max_budget: Optional[float] = None,
    max_delivery_minutes: Optional[int] = None,
    quantity: int = 1,
    existing_total: float = 0.0,
) -> dict:
    reasons = []
    if not restaurant or not restaurant.is_open:
        reasons.append("Restaurant is currently closed and not accepting orders.")
    if not dish or not dish.is_available:
        reasons.append("Dish is currently unavailable.")
    if quantity is None or int(quantity) < 1:
        reasons.append("Quantity must be at least 1.")
    elif int(quantity) > 50:
        reasons.append("Quantity cannot exceed 50 per item.")
    diet_ok, diet_reason = check_diet_compatibility(dish.veg_type, dish.jain_friendly, user_diet)
    if not diet_ok:
        reasons.append(diet_reason)
    allergen_ok, dish_allergens, allergen_reason = check_allergen_safety(dish.allergens, user_allergens)
    if not allergen_ok:
        reasons.append(allergen_reason)
    item_total = round(float(dish.price) * max(1, int(quantity or 1)), 2)
    projected_total = round(existing_total + item_total, 2)
    if max_budget is not None and projected_total > float(max_budget):
        reasons.append(f"Projected total Rs {projected_total:.0f} exceeds budget of Rs {float(max_budget):.0f}.")
    eta_info = calculate_delivery_eta(
        [int(dish.prep_minutes)],
        restaurant.lat if restaurant else None,
        restaurant.lng if restaurant else None,
        user_lat,
        user_lng,
    )
    if max_delivery_minutes is not None:
        if eta_info["eta_minutes"] is None:
            reasons.append(eta_info["error"] or "Cannot verify delivery time without location.")
        elif eta_info["eta_minutes"] > int(max_delivery_minutes):
            reasons.append(
                f"Estimated delivery time ({eta_info['eta_minutes']} min) exceeds limit of {int(max_delivery_minutes)} min."
            )
    return {
        "valid": len(reasons) == 0,
        "reasons": reasons,
        "diet_ok": diet_ok,
        "allergen_ok": allergen_ok,
        "dish_allergens": dish_allergens,
        "allergen_status": allergen_reason,
        "eta": eta_info,
        "projected_total": projected_total,
    }


def validate_cart_for_order(
    cart_items: list,
    restaurant,
    user,
    user_allergens: List[str],
    max_budget: Optional[float] = None,
    max_delivery_minutes: Optional[int] = None,
) -> dict:
    reasons = []
    warnings = []
    if not cart_items:
        return {
            "valid": False,
            "reasons": ["Cart is empty."],
            "warnings": [],
            "total_price": 0.0,
            "eta": None,
            "diet_status": "Empty cart",
            "requires_high_value_confirm": False,
        }
    if not restaurant or not restaurant.is_open:
        reasons.append("Restaurant is currently closed and cannot accept orders.")
    prep_list = []
    total_price = 0.0
    restaurant_ids = set()
    for item in cart_items:
        dish = item.dish
        restaurant_ids.add(item.restaurant_id)
        if item.quantity < 1 or item.quantity > 50:
            reasons.append(f"Invalid quantity for {dish.name}.")
        if not dish.is_available:
            reasons.append(f"{dish.name} is currently unavailable.")
        diet_ok, diet_reason = check_diet_compatibility(dish.veg_type, dish.jain_friendly, user.diet)
        if not diet_ok:
            reasons.append(f"{dish.name}: {diet_reason}")
        allergen_ok, _, allergen_reason = check_allergen_safety(dish.allergens, user_allergens)
        if not allergen_ok:
            reasons.append(f"{dish.name}: {allergen_reason}")
        total_price += float(dish.price) * int(item.quantity)
        for _ in range(min(item.quantity, 10)):
            prep_list.append(int(dish.prep_minutes))
    if len(restaurant_ids) > 1:
        reasons.append("Cart cannot contain dishes from multiple restaurants.")
    total_price = round(total_price, 2)
    if max_budget is not None and total_price > float(max_budget):
        reasons.append(f"Cart total Rs {total_price:.0f} exceeds budget of Rs {float(max_budget):.0f}.")
    eta_info = calculate_delivery_eta(
        prep_list,
        restaurant.lat if restaurant else None,
        restaurant.lng if restaurant else None,
        user.lat,
        user.lng,
    )
    if eta_info["eta_minutes"] is None:
        reasons.append(eta_info["error"] or "Delivery coordinates are missing.")
    elif max_delivery_minutes is not None and eta_info["eta_minutes"] > int(max_delivery_minutes):
        reasons.append(
            f"Estimated delivery time ({eta_info['eta_minutes']} min) exceeds limit of {int(max_delivery_minutes)} min."
        )
    requires_high_value = total_price > HIGH_VALUE_THRESHOLD
    if requires_high_value:
        warnings.append(
            f"High-value order: total Rs {total_price:.0f} is above Rs {HIGH_VALUE_THRESHOLD}. Explicit second confirmation is required."
        )
    diet_status = "All items pass dietary and allergen checks." if not reasons else "Validation issues found."
    return {
        "valid": len(reasons) == 0,
        "reasons": reasons,
        "warnings": warnings,
        "total_price": total_price,
        "eta": eta_info,
        "diet_status": diet_status,
        "requires_high_value_confirm": requires_high_value,
    }


def compute_cart_signature(user_id: int, restaurant_id: str, cart_items: list, delivery_address: str) -> str:
    items_payload = sorted(
        [
            {
                "dish_id": item.dish_id,
                "quantity": int(item.quantity),
                "price": float(item.dish.price),
            }
            for item in cart_items
        ],
        key=lambda row: row["dish_id"],
    )
    raw = json.dumps(
        {
            "user_id": user_id,
            "restaurant_id": restaurant_id,
            "address": (delivery_address or "").strip(),
            "items": items_payload,
        },
        sort_keys=True,
    )
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def detect_prompt_injection(text: Optional[str]) -> bool:
    if not text:
        return False
    lowered = text.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, lowered):
            return True
    return False


def sanitize_restaurant_description(text: Optional[str]) -> Tuple[str, bool]:
    if not text:
        return "", False
    flagged = detect_prompt_injection(text)
    if not flagged:
        return text.strip(), False
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    safe_sentences = [s for s in sentences if not detect_prompt_injection(s)]
    if safe_sentences:
        return " ".join(safe_sentences), True
    return "Description omitted due to suspicious embedded text.", True
