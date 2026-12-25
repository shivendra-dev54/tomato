from sqlalchemy.orm import Session

from models.user import User
from schemas.api_schema import (
	MenuItemCreate,
	MenuItemPatch,
	RestaurantCreate,
	RestaurantPatch,
)
from services import restaurant_service 
from controllers.utils.success import _success

def create_restaurant(db: Session, user: User, payload: RestaurantCreate):
	return _success(
		restaurant_service.create_restaurant(db, user, payload), "Restaurant created"
	)


def restaurants(db: Session):
	return _success(restaurant_service.list_restaurants(db))


def restaurant(db: Session, restaurant_id: int):
	return _success(restaurant_service.get_restaurant(db, restaurant_id))


def patch_restaurant(db: Session, user: User, payload: RestaurantPatch):
	return _success(restaurant_service.patch_restaurant(db, user, payload))


def restaurant_status(db: Session, user: User, is_open: bool):
	return _success(restaurant_service.set_restaurant_status(db, user, is_open))


def restaurant_orders(db: Session, user: User):
	return _success(restaurant_service.restaurant_orders(db, user))


def create_menu_item(db: Session, user: User, payload: MenuItemCreate):
	return _success(
		restaurant_service.create_menu_item(db, user, payload), "Menu item created"
	)


def owner_menu(db: Session, user: User):
	restaurant_data = restaurant_service.restaurant_profile(db, user)
	return _success(restaurant_service.list_menu(db, restaurant_data["id"]))


def owner_menu_item(db: Session, user: User, item_id: int):
	restaurant_data = restaurant_service.restaurant_profile(db, user)
	return _success(restaurant_service.get_menu_item(db, restaurant_data["id"], item_id))


def patch_menu_item(db: Session, user: User, item_id: int, payload: MenuItemPatch):
	return _success(restaurant_service.patch_menu_item(db, user, item_id, payload))


def delete_menu_item(db: Session, user: User, item_id: int):
	return _success(restaurant_service.delete_menu_item(db, user, item_id))


def public_menu(db: Session, restaurant_id: int):
	restaurant_service.get_restaurant(db, restaurant_id)
	return _success(restaurant_service.list_menu(db, restaurant_id, available_only=True))