from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.orm import relationship

from config.db_connect import Base


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )

    user = relationship("User", back_populates="customer")
    orders = relationship("Order", back_populates="customer")
