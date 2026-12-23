from sqlalchemy import (
    Column, Integer, String, ForeignKey,
    DateTime, Numeric, Enum, func
)
from sqlalchemy.orm import relationship

from config.db_connect import Base
from models.enums import PaymentStatus


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(
        Integer,
        ForeignKey("orders.id"),
        nullable=False
    )

    amount = Column(Numeric(10, 2), nullable=False)

    status = Column(
        Enum(PaymentStatus, name="payment_status"),
        default=PaymentStatus.PENDING,
        nullable=False
    )

    provider = Column(String(100))
    transaction_id = Column(String(255), unique=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )

    order = relationship("Order", back_populates="payments")
    events = relationship("PaymentEvent", back_populates="payment")


class PaymentEvent(Base):
    __tablename__ = "payment_events"

    id = Column(Integer, primary_key=True, index=True)

    event_id = Column(String(255), unique=True, nullable=False)

    payment_id = Column(
        Integer,
        ForeignKey("payments.id"),
        nullable=True
    )

    event_type = Column(String(100), nullable=False)

    received_at = Column(DateTime(timezone=True), server_default=func.now())

    payment = relationship("Payment", back_populates="events")
