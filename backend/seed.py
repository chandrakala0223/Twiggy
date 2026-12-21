import json
from sqlalchemy.orm import Session
from backend.auth import hash_password
from backend.config import CITY_DEFAULT_COORDS, DATA_DIR
from backend.models import Dish, Restaurant, User

DEMO_USERS = [
    {
        "name": "Demo Veg User",
        "email": "demo@twiggy.ai",
        "password": "DemoUser123!",
        "city": "Bengaluru",
        "delivery_address": "MG Road, Bengaluru",
        "lat": CITY_DEFAULT_COORDS["Bengaluru"][0],
        "lng": CITY_DEFAULT_COORDS["Bengaluru"][1],
        "diet": "veg",
        "allergens": ["peanut"],
        "default_budget": 500.0,
    },
    {
        "name": "Jain Foodie",
        "email": "jain@twiggy.ai",
        "password": "JainUser123!",
        "city": "Mumbai",
        "delivery_address": "Bandra West, Mumbai",
        "lat": CITY_DEFAULT_COORDS["Mumbai"][0],
        "lng": CITY_DEFAULT_COORDS["Mumbai"][1],
        "diet": "jain",
        "allergens": ["gluten"],
        "default_budget": 600.0,
    },
    {
        "name": "Allergy Safe User",
        "email": "allergy@twiggy.ai",
        "password": "SafeUser123!",
        "city": "Chennai",
        "delivery_address": "T Nagar, Chennai",
        "lat": CITY_DEFAULT_COORDS["Chennai"][0],
        "lng": CITY_DEFAULT_COORDS["Chennai"][1],
        "diet": "nonveg",
        "allergens": ["shellfish"],
        "default_budget": 700.0,
    },
]


def seed_restaurants_and_dishes(db: Session) -> dict:
    restaurants_path = DATA_DIR / "restaurants.json"
    dishes_path = DATA_DIR / "dishes.json"
    with open(restaurants_path, "r", encoding="utf-8") as file:
        restaurants_data = json.load(file)
    with open(dishes_path, "r", encoding="utf-8") as file:
        dishes_data = json.load(file)

    existing_rest_ids = {row[0] for row in db.query(Restaurant.id).all()}
    new_restaurants = []
    for item in restaurants_data:
        if item["id"] in existing_rest_ids:
            continue
        new_restaurants.append(
            Restaurant(
                id=item["id"],
                name=item["name"],
                city=item["city"],
                cuisine=item["cuisine"],
                description=item.get("description", ""),
                lat=float(item["lat"]),
                lng=float(item["lng"]),
                rating=float(item.get("rating", 0.0)),
                open_hours=item.get("open_hours", "10:00-23:00"),
                is_open=bool(item.get("is_open", True)),
                price_band=int(item.get("price_band", 2)),
            )
        )
    if new_restaurants:
        db.add_all(new_restaurants)
        db.commit()

    existing_dish_ids = {row[0] for row in db.query(Dish.id).all()}
    new_dishes = []
    for item in dishes_data:
        if item["id"] in existing_dish_ids:
            continue
        allergens_value = item.get("allergens")
        allergens_json = None if allergens_value is None else json.dumps(allergens_value)
        new_dishes.append(
            Dish(
                id=item["id"],
                restaurant_id=item["restaurant_id"],
                name=item["name"],
                veg_type=str(item.get("veg_type", "veg")).lower(),
                jain_friendly=bool(item.get("jain_friendly", False)),
                spice_level=int(item.get("spice_level", 0)),
                allergens=allergens_json,
                price=float(item["price"]),
                prep_minutes=int(item.get("prep_minutes", 15)),
                rating=float(item.get("rating", 0.0)),
                is_available=True,
            )
        )
    if new_dishes:
        db.add_all(new_dishes)
        db.commit()

    return {
        "restaurants_added": len(new_restaurants),
        "dishes_added": len(new_dishes),
        "restaurants_total": db.query(Restaurant).count(),
        "dishes_total": db.query(Dish).count(),
    }


def seed_demo_users(db: Session) -> int:
    added = 0
    for profile in DEMO_USERS:
        existing = db.query(User).filter(User.email == profile["email"]).first()
        if existing:
            continue
        user = User(
            name=profile["name"],
            email=profile["email"],
            password_hash=hash_password(profile["password"]),
            city=profile["city"],
            delivery_address=profile["delivery_address"],
            lat=profile["lat"],
            lng=profile["lng"],
            diet=profile["diet"],
            allergens=json.dumps(profile["allergens"]),
            default_budget=profile.get("default_budget"),
            is_eval=False,
        )
        db.add(user)
        added += 1
    if added:
        db.commit()
    return added


def seed_database(db: Session) -> dict:
    counts = seed_restaurants_and_dishes(db)
    demo_added = seed_demo_users(db)
    counts["demo_users_added"] = demo_added
    return counts
