from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from config.db_connect import get_db
from config.dependencies import require_role
from controllers import api_controller
from models.user import User
from schemas.api_schema import RiderAvailability, RiderLocationInput, RiderPatch

riders_router = APIRouter(prefix="/api/riders", tags=["Riders"])
rider_user = require_role("RIDER")


@riders_router.get("/me")
def rider_me(user: User = Depends(rider_user), db: Session = Depends(get_db)):
    return api_controller.rider_me(db, user)


@riders_router.patch("/me")
def patch_rider(
    payload: RiderPatch,
    user: User = Depends(rider_user),
    db: Session = Depends(get_db),
):
    return api_controller.patch_rider(db, user, payload)


@riders_router.patch("/me/availability")
def availability(
    payload: RiderAvailability,
    user: User = Depends(rider_user),
    db: Session = Depends(get_db),
):
    return api_controller.rider_availability(db, user, payload)


@riders_router.post("/{rider_id}/location")
def rider_location(
    rider_id: int,
    payload: RiderLocationInput,
    user: User = Depends(rider_user),
    db: Session = Depends(get_db),
):
    return api_controller.rider_location(db, user, rider_id, payload)


@riders_router.get("/{rider_id}/offers")
def offers(rider_id: int, user: User = Depends(rider_user), db: Session = Depends(get_db)):
    return api_controller.rider_offers(db, user, rider_id)


@riders_router.post("/{rider_id}/offers/{offer_id}/accept")
def accept_offer(
    rider_id: int,
    offer_id: int,
    user: User = Depends(rider_user),
    db: Session = Depends(get_db),
):
    return api_controller.offer_response(db, user, rider_id, offer_id, True)


@riders_router.post("/{rider_id}/offers/{offer_id}/reject")
def reject_offer(
    rider_id: int,
    offer_id: int,
    user: User = Depends(rider_user),
    db: Session = Depends(get_db),
):
    return api_controller.offer_response(db, user, rider_id, offer_id, False)


@riders_router.get("/me/deliveries")
def deliveries(user: User = Depends(rider_user), db: Session = Depends(get_db)):
    return api_controller.rider_deliveries(db, user)


@riders_router.get("/me/deliveries/active")
def active_deliveries(user: User = Depends(rider_user), db: Session = Depends(get_db)):
    return api_controller.rider_deliveries(db, user, active_only=True)
