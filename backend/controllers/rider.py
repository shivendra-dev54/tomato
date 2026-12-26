from sqlalchemy.orm import Session

from models.user import User
from schemas.api_schema import (
	RiderAvailability,
	RiderLocationInput,
	RiderPatch,
)
from services import rider_service 
from controllers.utils.success import _success

def rider_me(db: Session, user: User):
	return _success(rider_service.rider_profile(db, user))


def patch_rider(db: Session, user: User, payload: RiderPatch):
	return _success(rider_service.patch_rider(db, user, payload))


def rider_availability(db: Session, user: User, payload: RiderAvailability):
	return _success(rider_service.set_rider_availability(db, user, payload))


def rider_location(db: Session, user: User, rider_id: int, payload: RiderLocationInput):
	return _success(rider_service.update_rider_location(db, user, rider_id, payload))


def rider_offers(db: Session, user: User, rider_id: int):
	return _success(rider_service.rider_offers(db, user, rider_id))


def offer_response(db: Session, user: User, rider_id: int, offer_id: int, accept: bool):
	return _success(
		rider_service.respond_to_offer(db, user, rider_id, offer_id, accept)
	)


def rider_deliveries(db: Session, user: User, active_only: bool = False):
	return _success(rider_service.rider_deliveries(db, user, active_only))