from sqlalchemy import select
from sqlalchemy.orm import Session

from models.rider import Rider
from models.user import User

from services.utils.not_found import not_found

def rider_for_user(db: Session, user: User) -> Rider:
	rider = db.scalar(select(Rider).where(Rider.user_id == user.id))
	if rider is None:
		not_found("Rider profile")
	return rider