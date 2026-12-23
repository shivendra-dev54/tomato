import os

from fastapi import Response
from sqlalchemy.orm import Session

from services.auth_service import ACCESS_TOKEN_MINUTES, REFRESH_TOKEN_DAYS
from models.user import User
from schemas.api_schema import (
    AddressCreate,
    EvaluationActors,
    MenuItemCreate,
    MenuItemPatch,
    OrderCreate,
    ProfilePatch,
    RestaurantCreate,
    RestaurantPatch,
    RiderAvailability,
    RiderLocationInput,
    RiderPatch,
    SigninRequest,
    SignupRequest,
)
from services import auth_service, workflow_service
from utils.reponse_handler import response_handler


def _success(data, message: str = "Success") -> dict:
    return response_handler(200, message, data, True).model_dump(mode="json")


def _set_auth_cookies(response: Response, tokens: dict) -> None:
    secure = os.getenv("COOKIE_SECURE", "false").lower() in {"1", "true", "yes"}
    response.set_cookie(
        "access_token",
        tokens["access_token"],
        max_age=ACCESS_TOKEN_MINUTES * 60,
        path="/",
        httponly=True,
        secure=secure,
        samesite="lax",
    )
    response.set_cookie(
        "refresh_token",
        tokens["refresh_token"],
        max_age=REFRESH_TOKEN_DAYS * 24 * 60 * 60,
        path="/api/auth",
        httponly=True,
        secure=secure,
        samesite="lax",
    )


def _clear_auth_cookies(response: Response) -> None:
    secure = os.getenv("COOKIE_SECURE", "false").lower() in {"1", "true", "yes"}
    response.delete_cookie("access_token", path="/", httponly=True, secure=secure, samesite="lax")
    response.delete_cookie("refresh_token", path="/api/auth", httponly=True, secure=secure, samesite="lax")


def signup(db: Session, payload: SignupRequest, response: Response):
    tokens = auth_service.signup(db, payload)
    _set_auth_cookies(response, tokens)
    return _success(tokens["user"], "Account created")


def signin(db: Session, payload: SigninRequest, response: Response):
    tokens = auth_service.signin(db, payload)
    _set_auth_cookies(response, tokens)
    return _success(tokens["user"], "Signed in")


def refresh(db: Session, token: str, response: Response):
    tokens = auth_service.refresh_tokens(db, token)
    _set_auth_cookies(response, tokens)
    return _success(tokens["user"], "Token refreshed")


def logout(db: Session, user: User, access_token: str, response: Response):
    auth_service.logout(db, user, access_token)
    _clear_auth_cookies(response)
    return _success(None, "Signed out")


def me(user: User):
    return _success(auth_service.user_data(user))


def customer_me(db: Session, user: User):
    return _success(workflow_service.customer_profile(db, user))


def patch_customer(db: Session, user: User, payload: ProfilePatch):
    return _success(workflow_service.patch_customer(db, user, payload))


def customer_orders(db: Session, user: User):
    return _success(workflow_service.customer_orders(db, user))


def customer_addresses(db: Session, user: User):
    return _success(workflow_service.customer_addresses(db, user))


def create_customer_address(db: Session, user: User, payload: AddressCreate):
    return _success(workflow_service.create_customer_address(db, user, payload), "Address created")


def create_restaurant(db: Session, user: User, payload: RestaurantCreate):
    return _success(workflow_service.create_restaurant(db, user, payload), "Restaurant created")


def restaurants(db: Session):
    return _success(workflow_service.list_restaurants(db))


def restaurant(db: Session, restaurant_id: int):
    return _success(workflow_service.get_restaurant(db, restaurant_id))


def patch_restaurant(db: Session, user: User, payload: RestaurantPatch):
    return _success(workflow_service.patch_restaurant(db, user, payload))


def restaurant_status(db: Session, user: User, is_open: bool):
    return _success(workflow_service.set_restaurant_status(db, user, is_open))


def restaurant_orders(db: Session, user: User):
    return _success(workflow_service.restaurant_orders(db, user))


def create_menu_item(db: Session, user: User, payload: MenuItemCreate):
    return _success(workflow_service.create_menu_item(db, user, payload), "Menu item created")


def owner_menu(db: Session, user: User):
    restaurant_data = workflow_service.restaurant_profile(db, user)
    return _success(workflow_service.list_menu(db, restaurant_data["id"]))


def owner_menu_item(db: Session, user: User, item_id: int):
    restaurant_data = workflow_service.restaurant_profile(db, user)
    return _success(workflow_service.get_menu_item(db, restaurant_data["id"], item_id))


def patch_menu_item(db: Session, user: User, item_id: int, payload: MenuItemPatch):
    return _success(workflow_service.patch_menu_item(db, user, item_id, payload))


def delete_menu_item(db: Session, user: User, item_id: int):
    return _success(workflow_service.delete_menu_item(db, user, item_id))


def public_menu(db: Session, restaurant_id: int):
    workflow_service.get_restaurant(db, restaurant_id)
    return _success(workflow_service.list_menu(db, restaurant_id, available_only=True))


def create_order(db: Session, user: User, payload: OrderCreate):
    return _success(workflow_service.create_order(db, user, payload), "Order placed")


def get_order(db: Session, user: User, order_id: int):
    return _success(workflow_service.get_order(db, user, order_id))


def order_status(db: Session, user: User, order_id: int, status: str):
    return _success(workflow_service.update_order_status(db, user, order_id, status))


def cancel_order(db: Session, user: User, order_id: int):
    return _success(workflow_service.cancel_order(db, user, order_id))


def track_order(db: Session, user: User, order_id: int):
    return _success(workflow_service.track_order(db, user, order_id))


def order_history(db: Session, user: User, order_id: int):
    return _success(workflow_service.order_status_history(db, user, order_id))


def rider_me(db: Session, user: User):
    return _success(workflow_service.rider_profile(db, user))


def patch_rider(db: Session, user: User, payload: RiderPatch):
    return _success(workflow_service.patch_rider(db, user, payload))


def rider_availability(db: Session, user: User, payload: RiderAvailability):
    return _success(workflow_service.set_rider_availability(db, user, payload))


def rider_location(db: Session, user: User, rider_id: int, payload: RiderLocationInput):
    return _success(workflow_service.update_rider_location(db, user, rider_id, payload))


def rider_offers(db: Session, user: User, rider_id: int):
    return _success(workflow_service.rider_offers(db, user, rider_id))


def offer_response(db: Session, user: User, rider_id: int, offer_id: int, accept: bool):
    return _success(workflow_service.respond_to_offer(db, user, rider_id, offer_id, accept))


def rider_deliveries(db: Session, user: User, active_only: bool = False):
    return _success(workflow_service.rider_deliveries(db, user, active_only))


def delivery(db: Session, user: User, delivery_id: int):
    return _success(workflow_service.get_delivery(db, user, delivery_id))


def active_deliveries(db: Session, user: User):
    return _success(workflow_service.active_deliveries(db, user))


def pickup_delivery(db: Session, user: User, delivery_id: int):
    return _success(workflow_service.pickup_delivery(db, user, delivery_id))


def complete_delivery(db: Session, user: User, delivery_id: int):
    return _success(workflow_service.complete_delivery(db, user, delivery_id))


def payment_webhook(db: Session, payload):
    return _success(workflow_service.payment_webhook(
        db,
        payload.event_id,
        payload.payment_id,
        payload.event_type,
        payload.status,
        payload.transaction_id,
    ), "Webhook processed")


def order_payment(db: Session, user: User, order_id: int):
    return _success(workflow_service.order_payment(db, user, order_id))


def payment(db: Session, user: User, payment_id: int):
    return _success(workflow_service.get_payment(db, user, payment_id))


def support(question: str):
    return _success(workflow_service.support_answer(question))


def evaluation_actors(db: Session, payload: EvaluationActors):
    return _success(workflow_service.create_evaluation_actors(db, payload), "Evaluation actors created")
