from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from config.db_connect import get_db
from config.dependencies import get_current_user, require_role
from controllers import delivery
from models.user import User

deliveries_router = APIRouter(prefix="/api/deliveries", tags=["Deliveries"])
rider_user = require_role("RIDER")


@deliveries_router.get("/active")
def active_deliveries(
	user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
	return delivery.active_deliveries(db, user)


@deliveries_router.get("/{delivery_id}")
def get_delivery(
	delivery_id: int,
	user: User = Depends(get_current_user),
	db: Session = Depends(get_db),
):
	return delivery.delivery(db, user, delivery_id)


@deliveries_router.post("/{delivery_id}/pickup")
def pickup(
	delivery_id: int,
	user: User = Depends(rider_user),
	db: Session = Depends(get_db),
):
	return delivery.pickup_delivery(db, user, delivery_id)


@deliveries_router.post("/{delivery_id}/complete")
def complete(
	delivery_id: int,
	user: User = Depends(rider_user),
	db: Session = Depends(get_db),
):
	return delivery.complete_delivery(db, user, delivery_id)
