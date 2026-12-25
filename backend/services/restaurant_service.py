from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.menu import MenuItem
from models.order import Order
from models.restaurant import Restaurant
from models.user import User
from schemas.api_schema import (
	MenuItemCreate,
	MenuItemPatch,
	RestaurantCreate,
	RestaurantPatch,
)
from services.utils.not_found import not_found
from services.utils.order_data import order_data
from services.utils.restaurant_for_user import restaurant_for_user

def _restaurant_data(restaurant: Restaurant) -> dict:
	return {
		"id": restaurant.id,
		"user_id": restaurant.user_id,
		"name": restaurant.name,
		"description": restaurant.description,
		"address": restaurant.address,
		"latitude": restaurant.latitude,
		"longitude": restaurant.longitude,
		"is_open": restaurant.is_open,
	}


def _menu_data(item: MenuItem) -> dict:
	return {
		"id": item.id,
		"restaurant_id": item.restaurant_id,
		"name": item.name,
		"description": item.description,
		"price": float(item.price),
		"is_available": item.is_available,
	}

def create_restaurant(db: Session, user: User, payload: RestaurantCreate) -> dict:
	if (
		db.scalar(select(Restaurant.id).where(Restaurant.user_id == user.id))
		is not None
	):
		raise HTTPException(status_code=409, detail="Restaurant profile already exists")
	restaurant = Restaurant(user_id=user.id, **payload.model_dump())
	db.add(restaurant)
	db.commit()
	db.refresh(restaurant)
	return _restaurant_data(restaurant)


def list_restaurants(db: Session, open_only: bool = False) -> list[dict]:
	query = select(Restaurant).order_by(Restaurant.id)
	if open_only:
		query = query.where(Restaurant.is_open.is_(True))
	return [_restaurant_data(row) for row in db.scalars(query).all()]


def get_restaurant(db: Session, restaurant_id: int) -> dict:
	restaurant = db.get(Restaurant, restaurant_id)
	if restaurant is None:
		not_found("Restaurant")
	return _restaurant_data(restaurant)


def patch_restaurant(db: Session, user: User, patch: RestaurantPatch) -> dict:
	restaurant = restaurant_for_user(db, user)
	for key, value in patch.model_dump(exclude_unset=True).items():
		if value is not None or key == "description":
			setattr(restaurant, key, value)
	db.commit()
	return _restaurant_data(restaurant)


def restaurant_profile(db: Session, user: User) -> dict:
	return _restaurant_data(restaurant_for_user(db, user))


def set_restaurant_status(db: Session, user: User, is_open: bool) -> dict:
	restaurant = restaurant_for_user(db, user)
	restaurant.is_open = is_open
	db.commit()
	return _restaurant_data(restaurant)


def restaurant_orders(db: Session, user: User) -> list[dict]:
	restaurant = restaurant_for_user(db, user)
	orders = db.scalars(
		select(Order)
		.where(Order.restaurant_id == restaurant.id)
		.order_by(Order.created_at.desc())
	).all()
	return [order_data(order) for order in orders]


def create_menu_item(db: Session, user: User, payload: MenuItemCreate) -> dict:
	restaurant = restaurant_for_user(db, user)
	item = MenuItem(restaurant_id=restaurant.id, **payload.model_dump())
	db.add(item)
	db.commit()
	db.refresh(item)
	return _menu_data(item)


def list_menu(
	db: Session, restaurant_id: int, available_only: bool = False
) -> list[dict]:
	query = (
		select(MenuItem)
		.where(MenuItem.restaurant_id == restaurant_id)
		.order_by(MenuItem.id)
	)
	if available_only:
		query = query.where(MenuItem.is_available.is_(True))
	return [_menu_data(item) for item in db.scalars(query).all()]


def get_menu_item(db: Session, restaurant_id: int, item_id: int) -> dict:
	item = db.scalar(
		select(MenuItem).where(
			MenuItem.id == item_id,
			MenuItem.restaurant_id == restaurant_id,
		)
	)
	if item is None:
		not_found("Menu item")
	return _menu_data(item)


def patch_menu_item(
	db: Session, user: User, item_id: int, patch: MenuItemPatch
) -> dict:
	restaurant = restaurant_for_user(db, user)
	item = db.scalar(
		select(MenuItem).where(
			MenuItem.id == item_id,
			MenuItem.restaurant_id == restaurant.id,
		)
	)
	if item is None:
		not_found("Menu item")
	for key, value in patch.model_dump(exclude_unset=True).items():
		if value is not None or key == "description":
			setattr(item, key, value)
	db.commit()
	return _menu_data(item)


def delete_menu_item(db: Session, user: User, item_id: int) -> dict:
	restaurant = restaurant_for_user(db, user)
	item = db.scalar(
		select(MenuItem).where(
			MenuItem.id == item_id,
			MenuItem.restaurant_id == restaurant.id,
		)
	)
	if item is None:
		not_found("Menu item")
	if item.order_items:
		item.is_available = False
		db.commit()
		return {"id": item.id, "deleted": False, "is_available": False}
	db.delete(item)
	db.commit()
	return {"id": item_id, "deleted": True}