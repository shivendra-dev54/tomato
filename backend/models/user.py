from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from config.db_connect import Base
from models.enums import UserRole

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from models.address import Address
    from models.customer import Customer
    from models.restaurant import Restaurant
    from models.rider import Rider


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )

    phone: Mapped[str] = mapped_column(
        String(20), unique=True, nullable=False
    )

    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role"), nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    customer: Mapped["Customer | None"] = relationship(
    "Customer", back_populates="user", uselist=False
    )

    rider: Mapped["Rider | None"] = relationship(
        "Rider", back_populates="user", uselist=False
    )

    restaurant: Mapped["Restaurant | None"] = relationship(
        "Restaurant", back_populates="user", uselist=False
    )

    addresses: Mapped[list["Address"]] = relationship(
        "Address", back_populates="user"
    )