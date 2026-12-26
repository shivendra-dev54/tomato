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
