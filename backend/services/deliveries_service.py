from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.delivery import Delivery
from models.enums import (
	DeliveryStatus,
	OrderStatus,
	UserRole,
)
from models.order import Order, OrderStatusHistory
from models.user import User
from services.utils.customer_for_user import customer_for_user
from services.utils.restaurant_for_user import restaurant_for_user
from services.utils.delivery_data import delivery_data
from services.utils.rider_deliveries import rider_deliveries
from services.utils.not_found import not_found
from services.utils.rider_for_user import rider_for_user


def _delivery_for_user(db: Session, user: User, delivery_id: int) -> Delivery:
	delivery = db.get(Delivery, delivery_id)
	if delivery is None:
		not_found("Delivery")
	if user.role == UserRole.RIDER:
		allowed = delivery.rider_id == rider_for_user(db, user).id
	elif user.role == UserRole.CUSTOMER:
		allowed = delivery.order.customer.user_id == user.id
	elif user.role == UserRole.RESTAURANT:
		allowed = delivery.order.restaurant.user_id == user.id
	else:
		allowed = user.role == UserRole.ADMIN
	if not allowed:
		raise HTTPException(status_code=403, detail="You cannot access this delivery")
	return delivery

def get_delivery(db: Session, user: User, delivery_id: int) -> dict:
	return delivery_data(_delivery_for_user(db, user, delivery_id))

def active_deliveries(db: Session, user: User) -> list[dict]:
	if user.role == UserRole.RIDER:
		return rider_deliveries(db, user, active_only=True)
	query = select(Delivery).where(
		Delivery.status.in_([DeliveryStatus.ASSIGNED, DeliveryStatus.PICKED_UP])
	)
	if user.role == UserRole.CUSTOMER:
		customer = customer_for_user(db, user)
		query = query.join(Order).where(Order.customer_id == customer.id)
	elif user.role == UserRole.RESTAURANT:
		restaurant = restaurant_for_user(db, user)
		query = query.join(Order).where(Order.restaurant_id == restaurant.id)
	return [delivery_data(row) for row in db.scalars(query).all()]


def pickup_delivery(db: Session, user: User, delivery_id: int) -> dict:
	delivery = _delivery_for_user(db, user, delivery_id)
	if (
		user.role != UserRole.RIDER
		or delivery.status != DeliveryStatus.ASSIGNED
		or delivery.order.status != OrderStatus.READY
	):
		raise HTTPException(status_code=409, detail="Delivery cannot be picked up")
	delivery.status = DeliveryStatus.PICKED_UP
	delivery.picked_up_at = datetime.now(timezone.utc)
	order = delivery.order
	previous = order.status
	order.status = OrderStatus.PICKED_UP
	db.add(
		OrderStatusHistory(
			order_id=order.id, old_status=previous.value, new_status=order.status.value
		)
	)
	db.commit()
	return delivery_data(delivery)


def complete_delivery(db: Session, user: User, delivery_id: int) -> dict:
	delivery = _delivery_for_user(db, user, delivery_id)
	if user.role != UserRole.RIDER or delivery.status != DeliveryStatus.PICKED_UP:
		raise HTTPException(status_code=409, detail="Delivery cannot be completed")
	delivery.status = DeliveryStatus.DELIVERED
	delivery.delivered_at = datetime.now(timezone.utc)
	previous = delivery.order.status
	delivery.order.status = OrderStatus.DELIVERED
	db.add(
		OrderStatusHistory(
			order_id=delivery.order.id,
			old_status=previous.value,
			new_status=OrderStatus.DELIVERED.value,
		)
	)
	delivery.rider.is_available = True
	db.commit()
	return delivery_data(delivery)