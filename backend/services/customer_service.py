
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models.address import Address
from models.order import Order
from models.user import User
from schemas.api_schema import AddressCreate, ProfilePatch

from services.utils.customer_for_user import customer_for_user
from services.utils.order_data import order_data

def customer_profile(db: Session, user: User) -> dict:
	customer = customer_for_user(db, user)
	return {"id": customer.id, **_user_profile(user)}


def _user_profile(user: User) -> dict:
	return {
		"user_id": user.id,
		"name": user.name,
		"email": user.email,
		"phone": user.phone,
	}


def patch_customer(db: Session, user: User, patch: ProfilePatch) -> dict:
	customer_for_user(db, user)
	for key, value in patch.model_dump(exclude_unset=True).items():
		if value is not None:
			setattr(user, key, value)
	try:
		db.commit()
	except IntegrityError as exc:
		db.rollback()
		raise HTTPException(
			status_code=409, detail="Phone number is already registered"
		) from exc
	return customer_profile(db, user)


def customer_orders(db: Session, user: User) -> list[dict]:
	customer = customer_for_user(db, user)
	orders = db.scalars(
		select(Order)
		.where(Order.customer_id == customer.id)
		.order_by(Order.created_at.desc())
	).all()
	return [order_data(order) for order in orders]


def customer_addresses(db: Session, user: User) -> list[dict]:
	customer_for_user(db, user)
	addresses = db.scalars(
		select(Address).where(Address.user_id == user.id).order_by(Address.id)
	).all()
	return [
		{
			"id": address.id,
			"label": address.label,
			"address": address.address,
			"latitude": address.latitude,
			"longitude": address.longitude,
			"is_default": address.is_default,
		}
		for address in addresses
	]


def create_customer_address(db: Session, user: User, payload: AddressCreate) -> dict:
	customer_for_user(db, user)
	if payload.is_default:
		db.query(Address).filter(
			Address.user_id == user.id,
			Address.is_default.is_(True),
		).update({Address.is_default: False}, synchronize_session=False)
	address = Address(user_id=user.id, **payload.model_dump())
	db.add(address)
	db.commit()
	db.refresh(address)
	return {
		"id": address.id,
		"label": address.label,
		"address": address.address,
		"latitude": address.latitude,
		"longitude": address.longitude,
		"is_default": address.is_default,
	}