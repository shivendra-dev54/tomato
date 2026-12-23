from sqlalchemy import (
    Column, Integer, Float, ForeignKey, DateTime, func
)
from sqlalchemy.orm import relationship

from config.db_connect import Base


class RiderLocation(Base):
    __tablename__ = "rider_locations"

    id = Column(Integer, primary_key=True, index=True)

    rider_id = Column(
        Integer,
        ForeignKey("riders.id", ondelete="CASCADE"),
        nullable=False
    )

    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    recorded_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    rider = relationship("Rider", back_populates="locations")
