from sqlalchemy.orm import Session

from models.user import User
from services import workflow_service
from controllers.utils.success import _success

def payment_webhook(db: Session, payload):
	return _success(
		workflow_service.payment_webhook(
			db,
			payload.event_id,
			payload.payment_id,
			payload.event_type,
			payload.status,
			payload.transaction_id,
		),
		"Webhook processed",
	)


def order_payment(db: Session, user: User, order_id: int):
	return _success(workflow_service.order_payment(db, user, order_id))


def get_payment(db: Session, user: User, payment_id: int):
	return _success(workflow_service.get_payment(db, user, payment_id))