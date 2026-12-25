from sqlalchemy import select
from sqlalchemy.orm import Session

from models.restaurant import Restaurant
from models.user import User
from services.utils.not_found import not_found


def restaurant_for_user(db: Session, user: User) -> Restaurant:
	restaurant = db.scalar(select(Restaurant).where(Restaurant.user_id == user.id))
	if restaurant is None:
		not_found("Restaurant profile")
	return restaurant