from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models.delivery import Delivery
from models.enums import (
	DeliveryStatus,
	OrderStatus,
	PaymentStatus,
	UserRole,
)
from models.order import Order, OrderStatusHistory
from models.payment import Payment, PaymentEvent
from models.user import User
from schemas.api_schema import (
	EvaluationActors,
)
from services.utils.not_found import not_found
from services.utils.customer_for_user import customer_for_user
from services.utils.restaurant_for_user import restaurant_for_user
from services.utils.rider_for_user import rider_for_user
from services.utils.order_for_user import order_for_user
from services.utils.delivery_data import delivery_data
from services.utils.rider_deliveries import rider_deliveries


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


def order_payment(db: Session, user: User, order_id: int) -> dict:
	order = order_for_user(db, user, order_id)
	payment = db.scalar(
		select(Payment).where(Payment.order_id == order.id).order_by(Payment.id.desc())
	)
	if payment is None:
		not_found("Payment")
	return payment_data(payment)


def payment_data(payment: Payment) -> dict:
	return {
		"id": payment.id,
		"order_id": payment.order_id,
		"amount": float(payment.amount),
		"status": payment.status.value,
		"provider": payment.provider,
		"transaction_id": payment.transaction_id,
		"created_at": payment.created_at,
	}


def get_payment(db: Session, user: User, payment_id: int) -> dict:
	payment = db.get(Payment, payment_id)
	if payment is None:
		not_found("Payment")
	order_for_user(db, user, payment.order_id)
	return payment_data(payment)


def payment_webhook(
	db: Session,
	event_id: str,
	payment_id: int,
	event_type: str,
	status: str,
	transaction_id: str | None,
) -> dict:
	existing = db.scalar(select(PaymentEvent).where(PaymentEvent.event_id == event_id))
	if existing is not None:
		return {"event_id": event_id, "processed": True, "duplicate": True}
	payment = db.get(Payment, payment_id)
	if payment is None:
		not_found("Payment")
	try:
		payment.status = PaymentStatus(status.upper())
	except ValueError as exc:
		raise HTTPException(status_code=422, detail="Unknown payment status") from exc
	payment.provider = event_type
	if transaction_id is not None:
		payment.transaction_id = transaction_id
	db.add(
		PaymentEvent(
			event_id=event_id,
			payment_id=payment.id,
			event_type=event_type,
		)
	)
	try:
		db.commit()
	except IntegrityError as exc:
		db.rollback()
		raise HTTPException(
			status_code=409, detail="Payment event or transaction already exists"
		) from exc
	return {
		"event_id": event_id,
		"processed": True,
		"duplicate": False,
		"payment": payment_data(payment),
	}


def support_answer(question: str) -> dict:
	normalized = question.lower()
	if "cancel" in normalized:
		answer = "You can cancel an order while it is placed or accepted from its order details."
	elif "track" in normalized or "where" in normalized:
		answer = "Open the order tracking endpoint to view the current order status and rider location."
	elif "payment" in normalized or "refund" in normalized:
		answer = "Payment updates are shown with the order; refunds depend on the payment provider."
	else:
		answer = (
			"Please share your order ID and a brief description so support can help."
		)
	return {"answer": answer}


def create_evaluation_actors(db: Session, payload: EvaluationActors) -> list[dict]:
	from services.auth_service import create_user, user_data

	return [{"user": user_data(create_user(db, actor))} for actor in payload.users]
