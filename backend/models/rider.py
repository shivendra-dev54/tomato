from datetime import datetime

from sqlalchemy import Integer, ForeignKey, Boolean, DateTime
from sqlalchemy.orm import relationship, Mapped, mapped_column

from config.db_connect import Base


class Rider(Base):
    __tablename__ = "riders"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )

    capacity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=2
    )

    is_available: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False
    )

    last_seen_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    user = relationship("User", back_populates="rider")
    offers = relationship("RiderOffer", back_populates="rider")
    deliveries = relationship("Delivery", back_populates="rider")
    locations = relationship("RiderLocation", back_populates="rider")