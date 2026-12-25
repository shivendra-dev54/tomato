from sqlalchemy import select
from sqlalchemy.orm import Session

from models.customer import Customer
from models.user import User

from services.utils.not_found import not_found

def customer_for_user(db: Session, user: User) -> Customer:
	customer = db.scalar(select(Customer).where(Customer.user_id == user.id))
	if customer is None:
		not_found("Customer profile")
	return customer