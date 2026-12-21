from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from backend.database import Base


def utc_now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(200), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    city = Column(String(80), nullable=False, default="Bengaluru")
    delivery_address = Column(String(300), nullable=False, default="")
    lat = Column(Float, nullable=True)
    lng = Column(Float, nullable=True)
    diet = Column(String(30), nullable=False, default="veg")
    allergens = Column(Text, nullable=False, default="[]")
    default_budget = Column(Float, nullable=True)
    is_eval = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)

    cart_items = relationship("CartItem", back_populates="user", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="user", cascade="all, delete-orphan")


class Restaurant(Base):
    __tablename__ = "restaurants"

    id = Column(String(20), primary_key=True, index=True)
    name = Column(String(160), nullable=False, index=True)
    city = Column(String(80), nullable=False, index=True)
    cuisine = Column(String(80), nullable=False, index=True)
    description = Column(Text, nullable=False, default="")
    lat = Column(Float, nullable=False)
    lng = Column(Float, nullable=False)
    rating = Column(Float, nullable=False, default=0.0)
    open_hours = Column(String(60), nullable=False, default="10:00-23:00")
    is_open = Column(Boolean, nullable=False, default=True)
    price_band = Column(Integer, nullable=False, default=2)

    dishes = relationship("Dish", back_populates="restaurant", cascade="all, delete-orphan")


class Dish(Base):
    __tablename__ = "dishes"

    id = Column(String(20), primary_key=True, index=True)
    restaurant_id = Column(String(20), ForeignKey("restaurants.id"), nullable=False, index=True)
    name = Column(String(180), nullable=False, index=True)
    veg_type = Column(String(20), nullable=False, index=True)
    jain_friendly = Column(Boolean, nullable=False, default=False)
    spice_level = Column(Integer, nullable=False, default=0)
    allergens = Column(Text, nullable=True, default="[]")
    price = Column(Float, nullable=False)
    prep_minutes = Column(Integer, nullable=False, default=15)
    rating = Column(Float, nullable=False, default=0.0)
    is_available = Column(Boolean, nullable=False, default=True)

    restaurant = relationship("Restaurant", back_populates="dishes")


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (UniqueConstraint("user_id", "dish_id", name="uq_user_dish"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    restaurant_id = Column(String(20), ForeignKey("restaurants.id"), nullable=False)
    dish_id = Column(String(20), ForeignKey("dishes.id"), nullable=False)
    quantity = Column(Integer, nullable=False, default=1)

    user = relationship("User", back_populates="cart_items")
    restaurant = relationship("Restaurant")
    dish = relationship("Dish")


class OrderPreview(Base):
    __tablename__ = "order_previews"

    token = Column(String(80), primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    restaurant_id = Column(String(20), ForeignKey("restaurants.id"), nullable=False)
    cart_signature = Column(String(255), nullable=False)
    total_price = Column(Float, nullable=False)
    delivery_eta_minutes = Column(Integer, nullable=False)
    distance_km = Column(Float, nullable=False)
    delivery_address = Column(String(300), nullable=False)
    diet_status = Column(String(120), nullable=False)
    requires_high_value_confirm = Column(Boolean, nullable=False, default=False)
    invalidated = Column(Boolean, nullable=False, default=False)
    used = Column(Boolean, nullable=False, default=False)
    order_id = Column(String(40), nullable=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=utc_now, nullable=False)


class Order(Base):
    __tablename__ = "orders"

    id = Column(String(40), primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    restaurant_id = Column(String(20), ForeignKey("restaurants.id"), nullable=False)
    status = Column(String(40), nullable=False, default="Confirmed")
    total_price = Column(Float, nullable=False)
    delivery_eta_minutes = Column(Integer, nullable=False)
    distance_km = Column(Float, nullable=False, default=0.0)
    delivery_address = Column(String(300), nullable=False)
    confirmation_token = Column(String(80), unique=True, nullable=True)
    created_at = Column(DateTime, default=utc_now, nullable=False)
    updated_at = Column(DateTime, default=utc_now, nullable=False)

    user = relationship("User", back_populates="orders")
    restaurant = relationship("Restaurant")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(40), ForeignKey("orders.id"), nullable=False, index=True)
    dish_id = Column(String(20), ForeignKey("dishes.id"), nullable=False)
    dish_name = Column(String(180), nullable=False)
    unit_price = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False)

    order = relationship("Order", back_populates="items")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    role = Column(String(20), nullable=False)
    content = Column(Text, nullable=False)
    metadata_json = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime, default=utc_now, nullable=False)


class ConversationState(Base):
    __tablename__ = "conversation_states"

    user_id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    constraints_json = Column(Text, nullable=False, default="{}")
    pending_token = Column(String(80), nullable=True)
    updated_at = Column(DateTime, default=utc_now, nullable=False)
