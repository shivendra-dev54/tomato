from sqlalchemy import (
    Column, Integer, ForeignKey, DateTime,
    Enum, func, UniqueConstraint
)
from sqlalchemy.orm import relationship

from config.db_connect import Base
from models.enums import OfferStatus, DeliveryStatus


class RiderOffer(Base):
    __tablename__ = "rider_offers"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(
        Integer,
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False
    )

    rider_id = Column(
        Integer,
        ForeignKey("riders.id"),
        nullable=False
    )

    status = Column(
        Enum(OfferStatus, name="offer_status"),
        default=OfferStatus.PENDING,
        nullable=False
    )

    expires_at = Column(DateTime(timezone=True), nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    order = relationship("Order", back_populates="offers")
    rider = relationship("Rider", back_populates="offers")


class Delivery(Base):
    __tablename__ = "deliveries"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        unique=True,
        nullable=False
    )

    rider_id = Column(
        Integer,
        ForeignKey("riders.id"),
        nullable=False
    )

    status = Column(
        Enum(DeliveryStatus, name="delivery_status"),
        default=DeliveryStatus.ASSIGNED,
        nullable=False
    )

    assigned_at = Column(DateTime(timezone=True), server_default=func.now())

    picked_up_at = Column(DateTime(timezone=True))
    delivered_at = Column(DateTime(timezone=True))

    order = relationship("Order", back_populates="delivery")
    rider = relationship("Rider", back_populates="deliveries")
