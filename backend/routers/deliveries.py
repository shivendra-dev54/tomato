from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from config.db_connect import get_db
from config.dependencies import get_current_user, require_role
from controllers import api_controller
from models.user import User

deliveries_router = APIRouter(prefix="/api/deliveries", tags=["Deliveries"])
rider_user = require_role("RIDER")


@deliveries_router.get("/active")
def active_deliveries(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return api_controller.active_deliveries(db, user)


@deliveries_router.get("/{delivery_id}")
def get_delivery(
    delivery_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return api_controller.delivery(db, user, delivery_id)


@deliveries_router.post("/{delivery_id}/pickup")
def pickup(
    delivery_id: int,
    user: User = Depends(rider_user),
    db: Session = Depends(get_db),
):
    return api_controller.pickup_delivery(db, user, delivery_id)


@deliveries_router.post("/{delivery_id}/complete")
def complete(
    delivery_id: int,
    user: User = Depends(rider_user),
    db: Session = Depends(get_db),
):
    return api_controller.complete_delivery(db, user, delivery_id)
