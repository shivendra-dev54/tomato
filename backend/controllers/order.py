from sqlalchemy.orm import Session

from models.user import User
from schemas.api_schema import OrderCreate
from services import order_service
from controllers.utils.success import _success

def create_order(db: Session, user: User, payload: OrderCreate):
	return _success(order_service.create_order(db, user, payload), "Order placed")


def get_order(db: Session, user: User, order_id: int):
	return _success(order_service.get_order(db, user, order_id))


def order_status(db: Session, user: User, order_id: int, status: str):
	return _success(order_service.update_order_status(db, user, order_id, status))


def cancel_order(db: Session, user: User, order_id: int):
	return _success(order_service.cancel_order(db, user, order_id))


def track_order(db: Session, user: User, order_id: int):
	return _success(order_service.track_order(db, user, order_id))


def order_history(db: Session, user: User, order_id: int):
	return _success(order_service.order_status_history(db, user, order_id))