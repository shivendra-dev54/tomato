from sqlalchemy.orm import Session

from models.user import User
from schemas.api_schema import (
	AddressCreate,
	ProfilePatch,
)
from services import customer_service 
from controllers.utils.success import _success

def customer_me(db: Session, user: User):
	return _success(customer_service.customer_profile(db, user))


def patch_customer(db: Session, user: User, payload: ProfilePatch):
	return _success(customer_service.patch_customer(db, user, payload))


def customer_orders(db: Session, user: User):
	return _success(customer_service.customer_orders(db, user))


def customer_addresses(db: Session, user: User):
	return _success(customer_service.customer_addresses(db, user))


def create_customer_address(db: Session, user: User, payload: AddressCreate):
	return _success(
		customer_service.create_customer_address(db, user, payload), "Address created"
	)