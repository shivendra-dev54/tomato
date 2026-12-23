from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import NoReturn

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models.address import Address
from models.customer import Customer
from models.delivery import Delivery, RiderOffer
from models.enums import (
    DeliveryStatus,
    OfferStatus,
    OrderStatus,
    PaymentStatus,
    UserRole,
)
from models.menu import MenuItem
from models.order import Order, OrderItem, OrderStatusHistory
from models.payment import Payment, PaymentEvent
from models.restaurant import Restaurant
from models.rider import Rider
from models.tracking import RiderLocation
from models.user import User
from schemas.api_schema import (
    AddressCreate,
    EvaluationActors,
    MenuItemCreate,
    MenuItemPatch,
    OrderCreate,
    ProfilePatch,
    RestaurantCreate,
    RestaurantPatch,
    RiderAvailability,
    RiderLocationInput,
    RiderPatch,
)


def _not_found(entity: str) -> NoReturn:
    raise HTTPException(status_code=404, detail=f"{entity} not found")


def _restaurant_for_user(db: Session, user: User) -> Restaurant:
    restaurant = db.scalar(select(Restaurant).where(Restaurant.user_id == user.id))
    if restaurant is None:
        _not_found("Restaurant profile")
    return restaurant


def _customer_for_user(db: Session, user: User) -> Customer:
    customer = db.scalar(select(Customer).where(Customer.user_id == user.id))
    if customer is None:
        _not_found("Customer profile")
    return customer


def _rider_for_user(db: Session, user: User) -> Rider:
    rider = db.scalar(select(Rider).where(Rider.user_id == user.id))
    if rider is None:
        _not_found("Rider profile")
    return rider


def _restaurant_data(restaurant: Restaurant) -> dict:
    return {
        "id": restaurant.id,
        "user_id": restaurant.user_id,
        "name": restaurant.name,
        "description": restaurant.description,
        "address": restaurant.address,
        "latitude": restaurant.latitude,
        "longitude": restaurant.longitude,
        "is_open": restaurant.is_open,
    }


def _menu_data(item: MenuItem) -> dict:
    return {
        "id": item.id,
        "restaurant_id": item.restaurant_id,
        "name": item.name,
        "description": item.description,
        "price": float(item.price),
        "is_available": item.is_available,
    }


def _order_data(order: Order) -> dict:
    return {
        "id": order.id,
        "customer_id": order.customer_id,
        "restaurant_id": order.restaurant_id,
        "address_id": order.address_id,
        "status": order.status.value,
        "total": float(order.total),
        "created_at": order.created_at,
        "items": [
            {
                "id": item.id,
                "menu_item_id": item.menu_item_id,
                "name": item.menu_item.name,
                "quantity": item.quantity,
                "unit_price": float(item.unit_price),
            }
            for item in order.items
        ],
    }


def _rider_data(rider: Rider) -> dict:
    return {
        "id": rider.id,
        "user_id": rider.user_id,
        "name": rider.user.name,
        "email": rider.user.email,
        "phone": rider.user.phone,
        "capacity": rider.capacity,
        "is_available": rider.is_available,
        "last_seen_at": rider.last_seen_at,
    }


def _delivery_data(delivery: Delivery) -> dict:
    return {
        "id": delivery.id,
        "order_id": delivery.order_id,
        "rider_id": delivery.rider_id,
        "status": delivery.status.value,
        "assigned_at": delivery.assigned_at,
        "picked_up_at": delivery.picked_up_at,
        "delivered_at": delivery.delivered_at,
    }


def customer_profile(db: Session, user: User) -> dict:
    customer = _customer_for_user(db, user)
    return {"id": customer.id, **_user_profile(user)}


def _user_profile(user: User) -> dict:
    return {
        "user_id": user.id,
        "name": user.name,
        "email": user.email,
        "phone": user.phone,
    }


def patch_customer(db: Session, user: User, patch: ProfilePatch) -> dict:
    _customer_for_user(db, user)
    for key, value in patch.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(user, key, value)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Phone number is already registered") from exc
    return customer_profile(db, user)


def customer_orders(db: Session, user: User) -> list[dict]:
    customer = _customer_for_user(db, user)
    orders = db.scalars(
        select(Order).where(Order.customer_id == customer.id).order_by(Order.created_at.desc())
    ).all()
    return [_order_data(order) for order in orders]


def customer_addresses(db: Session, user: User) -> list[dict]:
    _customer_for_user(db, user)
    addresses = db.scalars(
        select(Address).where(Address.user_id == user.id).order_by(Address.id)
    ).all()
    return [
        {
            "id": address.id,
            "label": address.label,
            "address": address.address,
            "latitude": address.latitude,
            "longitude": address.longitude,
            "is_default": address.is_default,
        }
        for address in addresses
    ]


def create_customer_address(db: Session, user: User, payload: AddressCreate) -> dict:
    _customer_for_user(db, user)
    if payload.is_default:
        db.query(Address).filter(
            Address.user_id == user.id,
            Address.is_default.is_(True),
        ).update({Address.is_default: False}, synchronize_session=False)
    address = Address(user_id=user.id, **payload.model_dump())
    db.add(address)
    db.commit()
    db.refresh(address)
    return {
        "id": address.id,
        "label": address.label,
        "address": address.address,
        "latitude": address.latitude,
        "longitude": address.longitude,
        "is_default": address.is_default,
    }


def create_restaurant(db: Session, user: User, payload: RestaurantCreate) -> dict:
    if db.scalar(select(Restaurant.id).where(Restaurant.user_id == user.id)) is not None:
        raise HTTPException(status_code=409, detail="Restaurant profile already exists")
    restaurant = Restaurant(user_id=user.id, **payload.model_dump())
    db.add(restaurant)
    db.commit()
    db.refresh(restaurant)
    return _restaurant_data(restaurant)


def list_restaurants(db: Session, open_only: bool = False) -> list[dict]:
    query = select(Restaurant).order_by(Restaurant.id)
    if open_only:
        query = query.where(Restaurant.is_open.is_(True))
    return [_restaurant_data(row) for row in db.scalars(query).all()]


def get_restaurant(db: Session, restaurant_id: int) -> dict:
    restaurant = db.get(Restaurant, restaurant_id)
    if restaurant is None:
        _not_found("Restaurant")
    return _restaurant_data(restaurant)


def patch_restaurant(db: Session, user: User, patch: RestaurantPatch) -> dict:
    restaurant = _restaurant_for_user(db, user)
    for key, value in patch.model_dump(exclude_unset=True).items():
        if value is not None or key == "description":
            setattr(restaurant, key, value)
    db.commit()
    return _restaurant_data(restaurant)


def restaurant_profile(db: Session, user: User) -> dict:
    return _restaurant_data(_restaurant_for_user(db, user))


def set_restaurant_status(db: Session, user: User, is_open: bool) -> dict:
    restaurant = _restaurant_for_user(db, user)
    restaurant.is_open = is_open
    db.commit()
    return _restaurant_data(restaurant)


def restaurant_orders(db: Session, user: User) -> list[dict]:
    restaurant = _restaurant_for_user(db, user)
    orders = db.scalars(
        select(Order).where(Order.restaurant_id == restaurant.id).order_by(Order.created_at.desc())
    ).all()
    return [_order_data(order) for order in orders]


def create_menu_item(db: Session, user: User, payload: MenuItemCreate) -> dict:
    restaurant = _restaurant_for_user(db, user)
    item = MenuItem(restaurant_id=restaurant.id, **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return _menu_data(item)


def list_menu(db: Session, restaurant_id: int, available_only: bool = False) -> list[dict]:
    query = select(MenuItem).where(MenuItem.restaurant_id == restaurant_id).order_by(MenuItem.id)
    if available_only:
        query = query.where(MenuItem.is_available.is_(True))
    return [_menu_data(item) for item in db.scalars(query).all()]


def get_menu_item(db: Session, restaurant_id: int, item_id: int) -> dict:
    item = db.scalar(
        select(MenuItem).where(
            MenuItem.id == item_id,
            MenuItem.restaurant_id == restaurant_id,
        )
    )
    if item is None:
        _not_found("Menu item")
    return _menu_data(item)


def patch_menu_item(db: Session, user: User, item_id: int, patch: MenuItemPatch) -> dict:
    restaurant = _restaurant_for_user(db, user)
    item = db.scalar(
        select(MenuItem).where(
            MenuItem.id == item_id,
            MenuItem.restaurant_id == restaurant.id,
        )
    )
    if item is None:
        _not_found("Menu item")
    for key, value in patch.model_dump(exclude_unset=True).items():
        if value is not None or key == "description":
            setattr(item, key, value)
    db.commit()
    return _menu_data(item)


def delete_menu_item(db: Session, user: User, item_id: int) -> dict:
    restaurant = _restaurant_for_user(db, user)
    item = db.scalar(
        select(MenuItem).where(
            MenuItem.id == item_id,
            MenuItem.restaurant_id == restaurant.id,
        )
    )
    if item is None:
        _not_found("Menu item")
    if item.order_items:
        item.is_available = False
        db.commit()
        return {"id": item.id, "deleted": False, "is_available": False}
    db.delete(item)
    db.commit()
    return {"id": item_id, "deleted": True}


def create_order(db: Session, user: User, payload: OrderCreate) -> dict:
    customer = _customer_for_user(db, user)
    restaurant = db.get(Restaurant, payload.restaurant_id)
    address = db.get(Address, payload.address_id)
    if restaurant is None or not restaurant.is_open:
        raise HTTPException(status_code=404, detail="Open restaurant not found")
    if address is None or address.user_id != user.id:
        raise HTTPException(status_code=404, detail="Delivery address not found")

    item_ids = [line.menu_item_id for line in payload.items]
    if len(set(item_ids)) != len(item_ids):
        raise HTTPException(status_code=422, detail="Each menu item must appear only once")
    menu_items = db.scalars(
        select(MenuItem).where(
            MenuItem.id.in_(item_ids),
            MenuItem.restaurant_id == restaurant.id,
            MenuItem.is_available.is_(True),
        )
    ).all()
    by_id = {item.id: item for item in menu_items}
    if len(by_id) != len(item_ids):
        raise HTTPException(status_code=422, detail="One or more menu items are unavailable")

    total = sum((Decimal(str(by_id[line.menu_item_id].price)) * line.quantity for line in payload.items), Decimal("0"))
    order = Order(
        customer_id=customer.id,
        restaurant_id=restaurant.id,
        address_id=address.id,
        status=OrderStatus.PLACED,
        total=total,
    )
    db.add(order)
    db.flush()
    for line in payload.items:
        item = by_id[line.menu_item_id]
        db.add(OrderItem(
            order_id=order.id,
            menu_item_id=item.id,
            quantity=line.quantity,
            unit_price=Decimal(str(item.price)),
        ))
    db.add(OrderStatusHistory(order_id=order.id, old_status=None, new_status=OrderStatus.PLACED.value))
    db.add(Payment(order_id=order.id, amount=total, status=PaymentStatus.PENDING))
    expires = datetime.now(timezone.utc) + timedelta(minutes=30)
    for rider in db.scalars(select(Rider).where(Rider.is_available.is_(True))).all():
        db.add(RiderOffer(order_id=order.id, rider_id=rider.id, expires_at=expires))
    db.commit()
    db.refresh(order)
    return _order_data(order)


def _order_for_user(db: Session, user: User, order_id: int) -> Order:
    order = db.get(Order, order_id)
    if order is None:
        _not_found("Order")
    allowed = user.role == UserRole.ADMIN
    if user.role == UserRole.CUSTOMER:
        customer = _customer_for_user(db, user)
        allowed = order.customer_id == customer.id
    elif user.role == UserRole.RESTAURANT:
        restaurant = _restaurant_for_user(db, user)
        allowed = order.restaurant_id == restaurant.id
    elif user.role == UserRole.RIDER:
        rider = _rider_for_user(db, user)
        allowed = (
            (order.delivery is not None and order.delivery.rider_id == rider.id)
            or db.scalar(select(RiderOffer.id).where(
                RiderOffer.order_id == order.id,
                RiderOffer.rider_id == rider.id,
            )) is not None
        )
    if not allowed:
        raise HTTPException(status_code=403, detail="You cannot access this order")
    return order


def get_order(db: Session, user: User, order_id: int) -> dict:
    return _order_data(_order_for_user(db, user, order_id))


def update_order_status(db: Session, user: User, order_id: int, next_status: str) -> dict:
    order = _order_for_user(db, user, order_id)
    try:
        target = OrderStatus(next_status.upper())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Unknown order status") from exc
    transitions = {
        OrderStatus.PLACED: {OrderStatus.ACCEPTED},
        OrderStatus.ACCEPTED: {OrderStatus.READY},
    }
    if (
        user.role != UserRole.RESTAURANT
        or target not in transitions.get(order.status, set())
    ):
        raise HTTPException(status_code=409, detail="Invalid order status transition")
    previous = order.status
    order.status = target
    db.add(OrderStatusHistory(
        order_id=order.id,
        old_status=previous.value,
        new_status=target.value,
    ))
    db.commit()
    return _order_data(order)


def cancel_order(db: Session, user: User, order_id: int) -> dict:
    order = _order_for_user(db, user, order_id)
    if user.role != UserRole.CUSTOMER or order.status not in {
        OrderStatus.PLACED,
        OrderStatus.ACCEPTED,
    }:
        raise HTTPException(status_code=409, detail="Order cannot be cancelled")
    previous = order.status
    order.status = OrderStatus.CANCELLED
    db.add(OrderStatusHistory(
        order_id=order.id,
        old_status=previous.value,
        new_status=OrderStatus.CANCELLED.value,
    ))
    for offer in db.scalars(select(RiderOffer).where(
        RiderOffer.order_id == order.id,
        RiderOffer.status == OfferStatus.PENDING,
    )).all():
        offer.status = OfferStatus.CANCELLED
    db.commit()
    return _order_data(order)


def order_status_history(db: Session, user: User, order_id: int) -> list[dict]:
    order = _order_for_user(db, user, order_id)
    return [
        {"id": row.id, "old_status": row.old_status, "new_status": row.new_status, "changed_at": row.changed_at}
        for row in db.scalars(
            select(OrderStatusHistory)
            .where(OrderStatusHistory.order_id == order.id)
            .order_by(OrderStatusHistory.id)
        ).all()
    ]


def track_order(db: Session, user: User, order_id: int) -> dict:
    order = _order_for_user(db, user, order_id)
    location = None
    if order.delivery is not None:
        latest = db.scalar(
            select(RiderLocation)
            .where(RiderLocation.rider_id == order.delivery.rider_id)
            .order_by(RiderLocation.recorded_at.desc())
        )
        if latest is not None:
            location = {
                "latitude": latest.latitude,
                "longitude": latest.longitude,
                "recorded_at": latest.recorded_at,
            }
    return {"order_id": order.id, "status": order.status.value, "location": location}


def rider_profile(db: Session, user: User) -> dict:
    return _rider_data(_rider_for_user(db, user))


def patch_rider(db: Session, user: User, patch: RiderPatch) -> dict:
    rider = _rider_for_user(db, user)
    for key, value in patch.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(rider, key, value)
    db.commit()
    return _rider_data(rider)


def set_rider_availability(db: Session, user: User, payload: RiderAvailability) -> dict:
    rider = _rider_for_user(db, user)
    if payload.is_available and any(
        delivery.status in {DeliveryStatus.ASSIGNED, DeliveryStatus.PICKED_UP}
        for delivery in rider.deliveries
    ):
        raise HTTPException(status_code=409, detail="Complete the active delivery first")
    rider.is_available = payload.is_available
    db.commit()
    return _rider_data(rider)


def _rider_by_id(db: Session, user: User, rider_id: int) -> Rider:
    rider = db.get(Rider, rider_id)
    if rider is None:
        _not_found("Rider")
    if user.role != UserRole.ADMIN and _rider_for_user(db, user).id != rider.id:
        raise HTTPException(status_code=403, detail="You cannot access this rider")
    return rider


def update_rider_location(db: Session, user: User, rider_id: int, payload: RiderLocationInput) -> dict:
    rider = _rider_by_id(db, user, rider_id)
    location = RiderLocation(rider_id=rider.id, **payload.model_dump())
    rider.last_seen_at = datetime.now(timezone.utc)
    db.add(location)
    db.commit()
    db.refresh(location)
    return {"id": location.id, "rider_id": rider.id, **payload.model_dump(), "recorded_at": location.recorded_at}


def rider_offers(db: Session, user: User, rider_id: int) -> list[dict]:
    rider = _rider_by_id(db, user, rider_id)
    offers = db.scalars(
        select(RiderOffer)
        .where(RiderOffer.rider_id == rider.id, RiderOffer.status == OfferStatus.PENDING)
        .order_by(RiderOffer.created_at.desc())
    ).all()
    return [
        {"id": offer.id, "order_id": offer.order_id, "status": offer.status.value, "expires_at": offer.expires_at}
        for offer in offers
        if offer.expires_at.replace(tzinfo=timezone.utc) > datetime.now(timezone.utc)
    ]


def respond_to_offer(db: Session, user: User, rider_id: int, offer_id: int, accept: bool) -> dict:
    rider = _rider_by_id(db, user, rider_id)
    offer = db.get(RiderOffer, offer_id)
    if offer is None or offer.rider_id != rider.id:
        _not_found("Offer")
    if offer.status != OfferStatus.PENDING or offer.expires_at.replace(tzinfo=timezone.utc) <= datetime.now(timezone.utc):
        raise HTTPException(status_code=409, detail="Offer is no longer available")
    if accept:
        if not rider.is_available:
            raise HTTPException(status_code=409, detail="Rider is not available")
        existing_delivery = db.scalar(select(Delivery).where(Delivery.order_id == offer.order_id))
        if existing_delivery is not None:
            raise HTTPException(status_code=409, detail="Order already has a rider")
        offer.status = OfferStatus.ACCEPTED
        delivery = Delivery(order_id=offer.order_id, rider_id=rider.id)
        db.add(delivery)
        rider.is_available = False
        for other in db.scalars(select(RiderOffer).where(
            RiderOffer.order_id == offer.order_id,
            RiderOffer.id != offer.id,
            RiderOffer.status == OfferStatus.PENDING,
        )).all():
            other.status = OfferStatus.CANCELLED
    else:
        offer.status = OfferStatus.REJECTED
        delivery = None
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Order already has a rider") from exc
    return {
        "id": offer.id,
        "order_id": offer.order_id,
        "status": offer.status.value,
        "delivery": _delivery_data(delivery) if delivery is not None else None,
    }


def rider_deliveries(db: Session, user: User, active_only: bool = False) -> list[dict]:
    rider = _rider_for_user(db, user)
    query = select(Delivery).where(Delivery.rider_id == rider.id).order_by(Delivery.assigned_at.desc())
    if active_only:
        query = query.where(Delivery.status.in_([DeliveryStatus.ASSIGNED, DeliveryStatus.PICKED_UP]))
    return [_delivery_data(row) for row in db.scalars(query).all()]


def _delivery_for_user(db: Session, user: User, delivery_id: int) -> Delivery:
    delivery = db.get(Delivery, delivery_id)
    if delivery is None:
        _not_found("Delivery")
    if user.role == UserRole.RIDER:
        allowed = delivery.rider_id == _rider_for_user(db, user).id
    elif user.role == UserRole.CUSTOMER:
        allowed = delivery.order.customer.user_id == user.id
    elif user.role == UserRole.RESTAURANT:
        allowed = delivery.order.restaurant.user_id == user.id
    else:
        allowed = user.role == UserRole.ADMIN
    if not allowed:
        raise HTTPException(status_code=403, detail="You cannot access this delivery")
    return delivery


def get_delivery(db: Session, user: User, delivery_id: int) -> dict:
    return _delivery_data(_delivery_for_user(db, user, delivery_id))


def active_deliveries(db: Session, user: User) -> list[dict]:
    if user.role == UserRole.RIDER:
        return rider_deliveries(db, user, active_only=True)
    query = select(Delivery).where(
        Delivery.status.in_([DeliveryStatus.ASSIGNED, DeliveryStatus.PICKED_UP])
    )
    if user.role == UserRole.CUSTOMER:
        customer = _customer_for_user(db, user)
        query = query.join(Order).where(Order.customer_id == customer.id)
    elif user.role == UserRole.RESTAURANT:
        restaurant = _restaurant_for_user(db, user)
        query = query.join(Order).where(Order.restaurant_id == restaurant.id)
    return [_delivery_data(row) for row in db.scalars(query).all()]


def pickup_delivery(db: Session, user: User, delivery_id: int) -> dict:
    delivery = _delivery_for_user(db, user, delivery_id)
    if (
        user.role != UserRole.RIDER
        or delivery.status != DeliveryStatus.ASSIGNED
        or delivery.order.status != OrderStatus.READY
    ):
        raise HTTPException(status_code=409, detail="Delivery cannot be picked up")
    delivery.status = DeliveryStatus.PICKED_UP
    delivery.picked_up_at = datetime.now(timezone.utc)
    order = delivery.order
    previous = order.status
    order.status = OrderStatus.PICKED_UP
    db.add(OrderStatusHistory(order_id=order.id, old_status=previous.value, new_status=order.status.value))
    db.commit()
    return _delivery_data(delivery)


def complete_delivery(db: Session, user: User, delivery_id: int) -> dict:
    delivery = _delivery_for_user(db, user, delivery_id)
    if user.role != UserRole.RIDER or delivery.status != DeliveryStatus.PICKED_UP:
        raise HTTPException(status_code=409, detail="Delivery cannot be completed")
    delivery.status = DeliveryStatus.DELIVERED
    delivery.delivered_at = datetime.now(timezone.utc)
    previous = delivery.order.status
    delivery.order.status = OrderStatus.DELIVERED
    db.add(OrderStatusHistory(
        order_id=delivery.order.id,
        old_status=previous.value,
        new_status=OrderStatus.DELIVERED.value,
    ))
    delivery.rider.is_available = True
    db.commit()
    return _delivery_data(delivery)


def order_payment(db: Session, user: User, order_id: int) -> dict:
    order = _order_for_user(db, user, order_id)
    payment = db.scalar(select(Payment).where(Payment.order_id == order.id).order_by(Payment.id.desc()))
    if payment is None:
        _not_found("Payment")
    return payment_data(payment)


def payment_data(payment: Payment) -> dict:
    return {
        "id": payment.id,
        "order_id": payment.order_id,
        "amount": float(payment.amount),
        "status": payment.status.value,
        "provider": payment.provider,
        "transaction_id": payment.transaction_id,
        "created_at": payment.created_at,
    }


def get_payment(db: Session, user: User, payment_id: int) -> dict:
    payment = db.get(Payment, payment_id)
    if payment is None:
        _not_found("Payment")
    _order_for_user(db, user, payment.order_id)
    return payment_data(payment)


def payment_webhook(db: Session, event_id: str, payment_id: int, event_type: str, status: str, transaction_id: str | None) -> dict:
    existing = db.scalar(select(PaymentEvent).where(PaymentEvent.event_id == event_id))
    if existing is not None:
        return {"event_id": event_id, "processed": True, "duplicate": True}
    payment = db.get(Payment, payment_id)
    if payment is None:
        _not_found("Payment")
    try:
        payment.status = PaymentStatus(status.upper())
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Unknown payment status") from exc
    payment.provider = event_type
    if transaction_id is not None:
        payment.transaction_id = transaction_id
    db.add(PaymentEvent(
        event_id=event_id,
        payment_id=payment.id,
        event_type=event_type,
    ))
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Payment event or transaction already exists") from exc
    return {"event_id": event_id, "processed": True, "duplicate": False, "payment": payment_data(payment)}


def support_answer(question: str) -> dict:
    normalized = question.lower()
    if "cancel" in normalized:
        answer = "You can cancel an order while it is placed or accepted from its order details."
    elif "track" in normalized or "where" in normalized:
        answer = "Open the order tracking endpoint to view the current order status and rider location."
    elif "payment" in normalized or "refund" in normalized:
        answer = "Payment updates are shown with the order; refunds depend on the payment provider."
    else:
        answer = "Please share your order ID and a brief description so support can help."
    return {"answer": answer}


def create_evaluation_actors(db: Session, payload: EvaluationActors) -> list[dict]:
    from services.auth_service import create_user, user_data

    return [{"user": user_data(create_user(db, actor))} for actor in payload.users]
