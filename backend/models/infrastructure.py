from sqlalchemy import (
    Column, Integer, String, ForeignKey,
    DateTime, Enum, func, JSON
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from config.db_connect import Base
from models.enums import OutboxStatus


class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"

    id = Column(Integer, primary_key=True, index=True)

    key = Column(String(255), unique=True, nullable=False)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    response = Column(JSON().with_variant(JSONB, "postgresql"))

    expires_at = Column(DateTime(timezone=True), nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())


class OutboxEvent(Base):
    __tablename__ = "outbox_events"

    id = Column(Integer, primary_key=True, index=True)

    event_type = Column(String(100), nullable=False)

    payload = Column(JSON().with_variant(JSONB, "postgresql"), nullable=False)

    status = Column(
        Enum(OutboxStatus, name="outbox_status"),
        default=OutboxStatus.PENDING,
        nullable=False
    )

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    published_at = Column(DateTime(timezone=True))
