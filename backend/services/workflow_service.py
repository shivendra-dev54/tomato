from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models.enums import PaymentStatus
from models.payment import Payment, PaymentEvent
from models.user import User
from schemas.api_schema import (
	EvaluationActors,
)
from services.utils.not_found import not_found
from services.utils.order_for_user import order_for_user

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
