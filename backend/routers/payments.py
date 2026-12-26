from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from config.db_connect import get_db
from config.dependencies import get_current_user
from controllers.payment import payment_webhook, get_payment, order_payment
from models.user import User
from schemas.api_schema import PaymentWebhook
from services.payment_service import verify_webhook_signature

payments_router = APIRouter(prefix="/api", tags=["Payments"])


@payments_router.post("/payments/webhook")
def _payment_webhook(
	payload: PaymentWebhook,
	signature: str = Header(alias="X-Webhook-Signature"),
	db: Session = Depends(get_db),
):
	if not verify_webhook_signature(payload.model_dump(mode="json"), signature):
		raise HTTPException(status_code=401, detail="Invalid webhook signature")
	return payment_webhook(db=db, payload=payload)


@payments_router.get("/orders/{order_id}/payment")
def _order_payment(
	order_id: int,
	user: User = Depends(get_current_user),
	db: Session = Depends(get_db),
):
	return order_payment(db=db, user=user, order_id=order_id)


@payments_router.get("/payments/{payment_id}")
def payment(
	payment_id: int,
	user: User = Depends(get_current_user),
	db: Session = Depends(get_db),
):
	return get_payment(db, user, payment_id)
