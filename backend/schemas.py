from typing import Any, List, Optional
from pydantic import BaseModel, Field


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    email: str = Field(..., min_length=5, max_length=200)
    password: str = Field(..., min_length=6, max_length=128)
    city: str = Field(default="Bengaluru", min_length=1, max_length=80)
    delivery_address: str = Field(default="", max_length=300)
    lat: Optional[float] = None
    lng: Optional[float] = None
    diet: str = Field(default="veg")
    allergens: List[str] = Field(default_factory=list)
    other_allergens: str = Field(default="", max_length=300)
    default_budget: Optional[float] = Field(default=None, gt=0, le=100000)


class LoginRequest(BaseModel):
    email: str
    password: str


class ProfileUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    city: Optional[str] = Field(default=None, min_length=1, max_length=80)
    delivery_address: Optional[str] = Field(default=None, max_length=300)
    lat: Optional[float] = None
    lng: Optional[float] = None
    diet: Optional[str] = None
    allergens: Optional[List[str]] = None
    other_allergens: Optional[str] = Field(default=None, max_length=300)
    default_budget: Optional[float] = Field(default=None, gt=0, le=100000)


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    city: str
    delivery_address: str
    lat: Optional[float] = None
    lng: Optional[float] = None
    diet: str
    allergens: List[str]
    default_budget: Optional[float] = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class EvalTokenRequest(BaseModel):
    email: Optional[str] = None
    password: Optional[str] = None
    city: str = "Bengaluru"
    diet: str = "veg"
    allergens: List[str] = Field(default_factory=list)
    lat: Optional[float] = None
    lng: Optional[float] = None
    delivery_address: Optional[str] = None
    name: str = "Eval User"


class CartAddRequest(BaseModel):
    dish_id: str = Field(..., min_length=1)
    quantity: int = Field(default=1, ge=1, le=50)
    max_budget: Optional[float] = Field(default=None, gt=0)
    max_delivery_minutes: Optional[int] = Field(default=None, gt=0)


class CartUpdateRequest(BaseModel):
    quantity: int = Field(..., ge=1, le=50)


class OrderPreviewRequest(BaseModel):
    max_budget: Optional[float] = Field(default=None, gt=0)
    max_delivery_minutes: Optional[int] = Field(default=None, gt=0)
    delivery_address: Optional[str] = None


class OrderPlaceRequest(BaseModel):
    confirmation_token: str = Field(..., min_length=1)
    is_confirmed: bool = False
    high_value_confirmed: bool = False
    max_budget: Optional[float] = Field(default=None, gt=0)
    max_delivery_minutes: Optional[int] = Field(default=None, gt=0)


class ChatRequest(BaseModel):
    user_message: str = Field(..., min_length=1, max_length=2000)


class ChatResponse(BaseModel):
    reply: str
    tool_calls: List[dict[str, Any]] = Field(default_factory=list)
    recommendations: List[dict[str, Any]] = Field(default_factory=list)
    preview: Optional[dict[str, Any]] = None
    order: Optional[dict[str, Any]] = None
    cart: Optional[dict[str, Any]] = None
    constraints: dict[str, Any] = Field(default_factory=dict)
