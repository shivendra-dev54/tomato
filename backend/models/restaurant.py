from sqlalchemy import Integer, String, Boolean, Float, ForeignKey
from sqlalchemy.orm import relationship, Mapped, mapped_column

from config.db_connect import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    address: Mapped[str] = mapped_column(
        String(500), nullable=False
    )

    latitude: Mapped[float] = mapped_column(
        Float, nullable=False
    )

    longitude: Mapped[float] = mapped_column(
        Float, nullable=False
    )

    is_open: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    user = relationship(
        "User", back_populates="restaurant"
    )

    menu_items = relationship(
        "MenuItem", back_populates="restaurant"
    )

    orders = relationship(
        "Order", back_populates="restaurant"
    )