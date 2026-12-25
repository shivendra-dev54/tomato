from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.address import Address
from models.delivery import RiderOffer
from models.enums import (
	OfferStatus,
	OrderStatus,
	PaymentStatus,
	UserRole,
)
from models.menu import MenuItem
from models.order import Order, OrderItem, OrderStatusHistory
from models.payment import Payment
from models.restaurant import Restaurant
from models.rider import Rider
from models.tracking import RiderLocation
from models.user import User
from schemas.api_schema import OrderCreate
from services.utils.order_data import order_data
from services.utils.customer_for_user import customer_for_user
from services.utils.order_for_user import order_for_user

def create_order(db: Session, user: User, payload: OrderCreate) -> dict:
	customer = customer_for_user(db, user)
	restaurant = db.get(Restaurant, payload.restaurant_id)
	address = db.get(Address, payload.address_id)
	if restaurant is None or not restaurant.is_open:
		raise HTTPException(status_code=404, detail="Open restaurant not found")
	if address is None or address.user_id != user.id:
		raise HTTPException(status_code=404, detail="Delivery address not found")

	item_ids = [line.menu_item_id for line in payload.items]
	if len(set(item_ids)) != len(item_ids):
		raise HTTPException(
			status_code=422, detail="Each menu item must appear only once"
		)
	menu_items = db.scalars(
		select(MenuItem).where(
			MenuItem.id.in_(item_ids),
			MenuItem.restaurant_id == restaurant.id,
			MenuItem.is_available.is_(True),
		)
	).all()
	by_id = {item.id: item for item in menu_items}
	if len(by_id) != len(item_ids):
		raise HTTPException(
			status_code=422, detail="One or more menu items are unavailable"
		)

	total = sum(
		(
			Decimal(str(by_id[line.menu_item_id].price)) * line.quantity
			for line in payload.items
		),
		Decimal("0"),
	)
	order = Order(
		customer_id=customer.id,
		restaurant_id=restaurant.id,
		address_id=address.id,
		status=OrderStatus.PLACED,
		total=total,
	)
	db.add(order)
	db.flush()
	for line in payload.items:
		item = by_id[line.menu_item_id]
		db.add(
			OrderItem(
				order_id=order.id,
				menu_item_id=item.id,
				quantity=line.quantity,
				unit_price=Decimal(str(item.price)),
			)
		)
	db.add(
		OrderStatusHistory(
			order_id=order.id, old_status=None, new_status=OrderStatus.PLACED.value
		)
	)
	db.add(Payment(order_id=order.id, amount=total, status=PaymentStatus.PENDING))
	expires = datetime.now(timezone.utc) + timedelta(minutes=30)
	for rider in db.scalars(select(Rider).where(Rider.is_available.is_(True))).all():
		db.add(RiderOffer(order_id=order.id, rider_id=rider.id, expires_at=expires))
	db.commit()
	db.refresh(order)
	return order_data(order)


def get_order(db: Session, user: User, order_id: int) -> dict:
	return order_data(order_for_user(db, user, order_id))


def update_order_status(
	db: Session, user: User, order_id: int, next_status: str
) -> dict:
	order = order_for_user(db, user, order_id)
	try:
		target = OrderStatus(next_status.upper())
	except ValueError as exc:
		raise HTTPException(status_code=422, detail="Unknown order status") from exc
	transitions = {
		OrderStatus.PLACED: {OrderStatus.ACCEPTED},
		OrderStatus.ACCEPTED: {OrderStatus.READY},
	}
	if user.role != UserRole.RESTAURANT or target not in transitions.get(
		order.status, set()
	):
		raise HTTPException(status_code=409, detail="Invalid order status transition")
	previous = order.status
	order.status = target
	db.add(
		OrderStatusHistory(
			order_id=order.id,
			old_status=previous.value,
			new_status=target.value,
		)
	)
	db.commit()
	return order_data(order)


def cancel_order(db: Session, user: User, order_id: int) -> dict:
	order = order_for_user(db, user, order_id)
	if user.role != UserRole.CUSTOMER or order.status not in {
		OrderStatus.PLACED,
		OrderStatus.ACCEPTED,
	}:
		raise HTTPException(status_code=409, detail="Order cannot be cancelled")
	previous = order.status
	order.status = OrderStatus.CANCELLED
	db.add(
		OrderStatusHistory(
			order_id=order.id,
			old_status=previous.value,
			new_status=OrderStatus.CANCELLED.value,
		)
	)
	for offer in db.scalars(
		select(RiderOffer).where(
			RiderOffer.order_id == order.id,
			RiderOffer.status == OfferStatus.PENDING,
		)
	).all():
		offer.status = OfferStatus.CANCELLED
	db.commit()
	return order_data(order)


def order_status_history(db: Session, user: User, order_id: int) -> list[dict]:
	order = order_for_user(db, user, order_id)
	return [
		{
			"id": row.id,
			"old_status": row.old_status,
			"new_status": row.new_status,
			"changed_at": row.changed_at,
		}
		for row in db.scalars(
			select(OrderStatusHistory)
			.where(OrderStatusHistory.order_id == order.id)
			.order_by(OrderStatusHistory.id)
		).all()
	]


def track_order(db: Session, user: User, order_id: int) -> dict:
	order = order_for_user(db, user, order_id)
	location = None
	if order.delivery is not None:
		latest = db.scalar(
			select(RiderLocation)
			.where(RiderLocation.rider_id == order.delivery.rider_id)
			.order_by(RiderLocation.recorded_at.desc())
		)
		if latest is not None:
			location = {
				"latitude": latest.latitude,
				"longitude": latest.longitude,
				"recorded_at": latest.recorded_at,
			}
	return {"order_id": order.id, "status": order.status.value, "location": location}