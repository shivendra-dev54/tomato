from datetime import datetime

from sqlalchemy import (
    Integer,
    ForeignKey,
    DateTime,
    Enum,
    func,
)
from sqlalchemy.orm import relationship, Mapped, mapped_column

from config.db_connect import Base
from models.enums import OfferStatus, DeliveryStatus


class RiderOffer(Base):
    __tablename__ = "rider_offers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"),
        nullable=False
    )

    rider_id: Mapped[int] = mapped_column(
        ForeignKey("riders.id"),
        nullable=False
    )

    status: Mapped[OfferStatus] = mapped_column(
        Enum(OfferStatus, name="offer_status"),
        default=OfferStatus.PENDING,
        nullable=False
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    order = relationship("Order", back_populates="offers")
    rider = relationship("Rider", back_populates="offers")


class Delivery(Base):
    __tablename__ = "deliveries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    order_id: Mapped[int] = mapped_column(
        ForeignKey("orders.id"),
        unique=True,
        nullable=False
    )

    rider_id: Mapped[int] = mapped_column(
        ForeignKey("riders.id"),
        nullable=False
    )

    status: Mapped[DeliveryStatus] = mapped_column(
        Enum(DeliveryStatus, name="delivery_status"),
        default=DeliveryStatus.ASSIGNED,
        nullable=False
    )

    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    picked_up_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    delivered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    order = relationship("Order", back_populates="delivery")
    rider = relationship("Rider", back_populates="deliveries")