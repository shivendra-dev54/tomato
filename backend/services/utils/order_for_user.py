from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.delivery import RiderOffer
from models.enums import UserRole
from models.order import Order
from models.user import User
from services.utils.not_found import not_found
from services.utils.customer_for_user import customer_for_user
from services.utils.restaurant_for_user import restaurant_for_user
from services.utils.rider_for_user import rider_for_user

def order_for_user(db: Session, user: User, order_id: int) -> Order:
	order = db.get(Order, order_id)
	if order is None:
		not_found("Order")
	allowed = user.role == UserRole.ADMIN
	if user.role == UserRole.CUSTOMER:
		customer = customer_for_user(db, user)
		allowed = order.customer_id == customer.id
	elif user.role == UserRole.RESTAURANT:
		restaurant = restaurant_for_user(db, user)
		allowed = order.restaurant_id == restaurant.id
	elif user.role == UserRole.RIDER:
		rider = rider_for_user(db, user)
		allowed = (
			order.delivery is not None and order.delivery.rider_id == rider.id
		) or db.scalar(
			select(RiderOffer.id).where(
				RiderOffer.order_id == order.id,
				RiderOffer.rider_id == rider.id,
			)
		) is not None
	if not allowed:
		raise HTTPException(status_code=403, detail="You cannot access this order")
	return order