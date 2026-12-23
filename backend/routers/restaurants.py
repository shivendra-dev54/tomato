from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from config.db_connect import get_db
from config.dependencies import get_current_user, require_role
from controllers import api_controller
from models.user import User
from schemas.api_schema import (
    MenuItemCreate,
    MenuItemPatch,
    RestaurantCreate,
    RestaurantPatch,
    RestaurantStatus,
)

restaurants_router = APIRouter(prefix="/api/restaurants", tags=["Restaurants"])
restaurant_user = require_role("RESTAURANT")


@restaurants_router.post("")
def create_restaurant(
    payload: RestaurantCreate,
    user: User = Depends(restaurant_user),
    db: Session = Depends(get_db),
):
    return api_controller.create_restaurant(db, user, payload)


@restaurants_router.get("")
def list_restaurants(db: Session = Depends(get_db)):
    return api_controller.restaurants(db)


@restaurants_router.get("/{restaurant_id}")
def get_restaurant(restaurant_id: int, db: Session = Depends(get_db)):
    return api_controller.restaurant(db, restaurant_id)


@restaurants_router.patch("/me")
def patch_restaurant(
    payload: RestaurantPatch,
    user: User = Depends(restaurant_user),
    db: Session = Depends(get_db),
):
    return api_controller.patch_restaurant(db, user, payload)


@restaurants_router.patch("/me/status")
def restaurant_status(
    payload: RestaurantStatus,
    user: User = Depends(restaurant_user),
    db: Session = Depends(get_db),
):
    return api_controller.restaurant_status(db, user, payload.is_open)


@restaurants_router.get("/me/orders")
def restaurant_orders(user: User = Depends(restaurant_user), db: Session = Depends(get_db)):
    return api_controller.restaurant_orders(db, user)


@restaurants_router.post("/me/menu")
def create_menu_item(
    payload: MenuItemCreate,
    user: User = Depends(restaurant_user),
    db: Session = Depends(get_db),
):
    return api_controller.create_menu_item(db, user, payload)


@restaurants_router.get("/me/menu")
def owner_menu(user: User = Depends(restaurant_user), db: Session = Depends(get_db)):
    return api_controller.owner_menu(db, user)


@restaurants_router.get("/me/menu/{item_id}")
def owner_menu_item(item_id: int, user: User = Depends(restaurant_user), db: Session = Depends(get_db)):
    return api_controller.owner_menu_item(db, user, item_id)


@restaurants_router.patch("/me/menu/{item_id}")
def patch_menu_item(
    item_id: int,
    payload: MenuItemPatch,
    user: User = Depends(restaurant_user),
    db: Session = Depends(get_db),
):
    return api_controller.patch_menu_item(db, user, item_id, payload)


@restaurants_router.delete("/me/menu/{item_id}")
def delete_menu_item(item_id: int, user: User = Depends(restaurant_user), db: Session = Depends(get_db)):
    return api_controller.delete_menu_item(db, user, item_id)


@restaurants_router.get("/{restaurant_id}/menu")
def public_menu(restaurant_id: int, db: Session = Depends(get_db)):
    return api_controller.public_menu(db, restaurant_id)
