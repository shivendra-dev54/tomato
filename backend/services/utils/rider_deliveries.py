from sqlalchemy import select
from sqlalchemy.orm import Session

from models.delivery import Delivery
from models.enums import DeliveryStatus
from models.user import User
from services.utils.rider_for_user import rider_for_user
from services.utils.delivery_data import delivery_data

def rider_deliveries(db: Session, user: User, active_only: bool = False) -> list[dict]:
	rider = rider_for_user(db, user)
	query = (
		select(Delivery)
		.where(Delivery.rider_id == rider.id)
		.order_by(Delivery.assigned_at.desc())
	)
	if active_only:
		query = query.where(
			Delivery.status.in_([DeliveryStatus.ASSIGNED, DeliveryStatus.PICKED_UP])
		)
	return [delivery_data(row) for row in db.scalars(query).all()]