from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.orm import Session

from config.db_connect import get_db
from config.dependencies import get_current_user
from controllers import api_controller
from models.user import User
from schemas.api_schema import PaymentWebhook
from services.payment_service import verify_webhook_signature

payments_router = APIRouter(prefix="/api", tags=["Payments"])


@payments_router.post("/payments/webhook")
def payment_webhook(
    payload: PaymentWebhook,
    signature: str = Header(alias="X-Webhook-Signature"),
    db: Session = Depends(get_db),
):
    if not verify_webhook_signature(payload.model_dump(mode="json"), signature):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")
    return api_controller.payment_webhook(db, payload)


@payments_router.get("/orders/{order_id}/payment")
def order_payment(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return api_controller.order_payment(db, user, order_id)


@payments_router.get("/payments/{payment_id}")
def payment(
    payment_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return api_controller.payment(db, user, payment_id)
