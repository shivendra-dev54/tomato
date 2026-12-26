from sqlalchemy.orm import Session

from models.user import User
from services import deliveries_service 
from controllers.utils.success import _success

def delivery(db: Session, user: User, delivery_id: int):
	return _success(deliveries_service.get_delivery(db, user, delivery_id))


def active_deliveries(db: Session, user: User):
	return _success(deliveries_service.active_deliveries(db, user))


def pickup_delivery(db: Session, user: User, delivery_id: int):
	return _success(deliveries_service.pickup_delivery(db, user, delivery_id))


def complete_delivery(db: Session, user: User, delivery_id: int):
	return _success(deliveries_service.complete_delivery(db, user, delivery_id))