from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from config.db_connect import get_db
from config.dependencies import require_role
from controllers import api_controller
from models.user import User
from schemas.api_schema import AddressCreate, ProfilePatch

customers_router = APIRouter(prefix="/api/customers", tags=["Customers"])
customer_user = require_role("CUSTOMER")


@customers_router.get("/me")
def customer_me(user: User = Depends(customer_user), db: Session = Depends(get_db)):
    return api_controller.customer_me(db, user)


@customers_router.patch("/me")
def patch_customer(
    payload: ProfilePatch,
    user: User = Depends(customer_user),
    db: Session = Depends(get_db),
):
    return api_controller.patch_customer(db, user, payload)


@customers_router.get("/me/orders")
def customer_orders(user: User = Depends(customer_user), db: Session = Depends(get_db)):
    return api_controller.customer_orders(db, user)


@customers_router.post("/me/addresses")
def create_customer_address(
    payload: AddressCreate,
    user: User = Depends(customer_user),
    db: Session = Depends(get_db),
):
    return api_controller.create_customer_address(db, user, payload)


@customers_router.get("/me/addresses")
def customer_addresses(user: User = Depends(customer_user), db: Session = Depends(get_db)):
    return api_controller.customer_addresses(db, user)


