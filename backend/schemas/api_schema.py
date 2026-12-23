from enum import Enum

from pydantic import BaseModel, Field


class Role(str, Enum):
    CUSTOMER = "CUSTOMER"
    RESTAURANT = "RESTAURANT"
    RIDER = "RIDER"


class SignupRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=255)
    phone: str = Field(min_length=3, max_length=20)
    password: str = Field(min_length=8, max_length=128)
    role: Role = Role.CUSTOMER


class SigninRequest(BaseModel):
    email: str
    password: str


class ProfilePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    phone: str | None = Field(default=None, min_length=3, max_length=20)


class AddressCreate(BaseModel):
    label: str | None = Field(default=None, max_length=50)
    address: str = Field(min_length=1, max_length=500)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    is_default: bool = False


class RestaurantCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    address: str = Field(min_length=1, max_length=500)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class RestaurantPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    address: str | None = Field(default=None, min_length=1, max_length=500)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)


class RestaurantStatus(BaseModel):
    is_open: bool


class MenuItemCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    price: float = Field(ge=0)
    is_available: bool = True


class MenuItemPatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = Field(default=None, max_length=500)
    price: float | None = Field(default=None, ge=0)
    is_available: bool | None = None


class OrderLine(BaseModel):
    menu_item_id: int = Field(gt=0)
    quantity: int = Field(gt=0, le=100)


class OrderCreate(BaseModel):
    restaurant_id: int = Field(gt=0)
    address_id: int = Field(gt=0)
    items: list[OrderLine] = Field(min_length=1)


class OrderStatusChange(BaseModel):
    status: str


class RiderPatch(BaseModel):
    capacity: int | None = Field(default=None, ge=1, le=10)


class RiderAvailability(BaseModel):
    is_available: bool


class RiderLocationInput(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class PaymentWebhook(BaseModel):
    event_id: str = Field(min_length=1, max_length=255)
    payment_id: int = Field(gt=0)
    event_type: str = Field(min_length=1, max_length=100)
    status: str
    transaction_id: str | None = Field(default=None, max_length=255)


class SupportQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class EvaluationActors(BaseModel):
    users: list[SignupRequest] = Field(min_length=1, max_length=20)


