from sqlalchemy import (
    Column, Integer, ForeignKey, Boolean, DateTime, func
)
from sqlalchemy.orm import relationship

from config.db_connect import Base


class Rider(Base):
    __tablename__ = "riders"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )

    capacity = Column(Integer, nullable=False, default=2)
    is_available = Column(Boolean, default=True, nullable=False)

    last_seen_at = Column(DateTime(timezone=True))

    user = relationship("User", back_populates="rider")
    offers = relationship("RiderOffer", back_populates="rider")
    deliveries = relationship("Delivery", back_populates="rider")
    locations = relationship("RiderLocation", back_populates="rider")
