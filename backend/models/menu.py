from sqlalchemy import Integer, String, Float, Boolean, ForeignKey
from sqlalchemy.orm import relationship, Mapped, mapped_column

from config.db_connect import Base

class MenuItem(Base):
    __tablename__ = "menu_items"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    restaurant_id: Mapped[int] = mapped_column(
        ForeignKey("restaurants.id", ondelete="CASCADE"),
        nullable=False,
    )

    name: Mapped[str] = mapped_column(
        String(150), nullable=False
    )

    description: Mapped[str | None] = mapped_column(
        String(500), nullable=True
    )

    price: Mapped[float] = mapped_column(
        Float, nullable=False
    )

    is_available: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    restaurant = relationship(
        "Restaurant", back_populates="menu_items"
    )

    order_items = relationship(
        "OrderItem", back_populates="menu_item"
    )
