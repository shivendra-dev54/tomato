from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models.delivery import Delivery, RiderOffer
from models.enums import (
	DeliveryStatus,
	OfferStatus,
	UserRole,
)
from models.rider import Rider
from models.tracking import RiderLocation
from models.user import User
from schemas.api_schema import (
	RiderAvailability,
	RiderLocationInput,
	RiderPatch,
)
from services.utils.not_found import not_found
from services.utils.rider_for_user import rider_for_user
from services.utils.delivery_data import delivery_data
from services.utils.rider_deliveries import rider_deliveries


def _rider_data(rider: Rider) -> dict:
	return {
		"id": rider.id,
		"user_id": rider.user_id,
		"name": rider.user.name,
		"email": rider.user.email,
		"phone": rider.user.phone,
		"capacity": rider.capacity,
		"is_available": rider.is_available,
		"last_seen_at": rider.last_seen_at,
	}

def rider_profile(db: Session, user: User) -> dict:
	return _rider_data(rider_for_user(db, user))


def patch_rider(db: Session, user: User, patch: RiderPatch) -> dict:
	rider = rider_for_user(db, user)
	for key, value in patch.model_dump(exclude_unset=True).items():
		if value is not None:
			setattr(rider, key, value)
	db.commit()
	return _rider_data(rider)


def set_rider_availability(db: Session, user: User, payload: RiderAvailability) -> dict:
	rider = rider_for_user(db, user)
	if payload.is_available and any(
		delivery.status in {DeliveryStatus.ASSIGNED, DeliveryStatus.PICKED_UP}
		for delivery in rider.deliveries
	):
		raise HTTPException(
			status_code=409, detail="Complete the active delivery first"
		)
	rider.is_available = payload.is_available
	db.commit()
	return _rider_data(rider)


def _rider_by_id(db: Session, user: User, rider_id: int) -> Rider:
	rider = db.get(Rider, rider_id)
	if rider is None:
		not_found("Rider")
	if user.role != UserRole.ADMIN and rider_for_user(db, user).id != rider.id:
		raise HTTPException(status_code=403, detail="You cannot access this rider")
	return rider


def update_rider_location(
	db: Session, user: User, rider_id: int, payload: RiderLocationInput
) -> dict:
	rider = _rider_by_id(db, user, rider_id)
	location = RiderLocation(rider_id=rider.id, **payload.model_dump())
	rider.last_seen_at = datetime.now(timezone.utc)
	db.add(location)
	db.commit()
	db.refresh(location)
	return {
		"id": location.id,
		"rider_id": rider.id,
		**payload.model_dump(),
		"recorded_at": location.recorded_at,
	}


def rider_offers(db: Session, user: User, rider_id: int) -> list[dict]:
	rider = _rider_by_id(db, user, rider_id)
	offers = db.scalars(
		select(RiderOffer)
		.where(
			RiderOffer.rider_id == rider.id, RiderOffer.status == OfferStatus.PENDING
		)
		.order_by(RiderOffer.created_at.desc())
	).all()
	return [
		{
			"id": offer.id,
			"order_id": offer.order_id,
			"status": offer.status.value,
			"expires_at": offer.expires_at,
		}
		for offer in offers
		if offer.expires_at.replace(tzinfo=timezone.utc) > datetime.now(timezone.utc)
	]


def respond_to_offer(
	db: Session, user: User, rider_id: int, offer_id: int, accept: bool
) -> dict:
	rider = _rider_by_id(db, user, rider_id)
	offer = db.get(RiderOffer, offer_id)
	if offer is None or offer.rider_id != rider.id:
		not_found("Offer")
	if offer.status != OfferStatus.PENDING or offer.expires_at.replace(
		tzinfo=timezone.utc
	) <= datetime.now(timezone.utc):
		raise HTTPException(status_code=409, detail="Offer is no longer available")
	if accept:
		if not rider.is_available:
			raise HTTPException(status_code=409, detail="Rider is not available")
		existing_delivery = db.scalar(
			select(Delivery).where(Delivery.order_id == offer.order_id)
		)
		if existing_delivery is not None:
			raise HTTPException(status_code=409, detail="Order already has a rider")
		offer.status = OfferStatus.ACCEPTED
		delivery = Delivery(order_id=offer.order_id, rider_id=rider.id)
		db.add(delivery)
		rider.is_available = False
		for other in db.scalars(
			select(RiderOffer).where(
				RiderOffer.order_id == offer.order_id,
				RiderOffer.id != offer.id,
				RiderOffer.status == OfferStatus.PENDING,
			)
		).all():
			other.status = OfferStatus.CANCELLED
	else:
		offer.status = OfferStatus.REJECTED
		delivery = None
	try:
		db.commit()
	except IntegrityError as exc:
		db.rollback()
		raise HTTPException(
			status_code=409, detail="Order already has a rider"
		) from exc
	return {
		"id": offer.id,
		"order_id": offer.order_id,
		"status": offer.status.value,
		"delivery": delivery_data(delivery) if delivery is not None else None,
	}
