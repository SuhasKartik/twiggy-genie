
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    String,
    Text,
    Boolean,
    Numeric,
    DateTime,
    CheckConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4,
    )

    name: Mapped[str] = mapped_column(String(100))

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
    )

    password_hash: Mapped[str] = mapped_column(
        String(255)
    )

    city: Mapped[str] = mapped_column(
        String(100),
        index=True,
    )

    address: Mapped[str] = mapped_column(
        Text,
        default="",
    )

    diet: Mapped[str] = mapped_column(
        String(20),
        default="nonveg",
    )

    allergens: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    budget: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        default=Decimal("500.00"),
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
    )

    is_eval_user: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "diet IN ('veg', 'jain', 'eggetarian', 'nonveg')",
            name="valid_user_diet",
        ),
        CheckConstraint(
            "budget > 0",
            name="positive_user_budget",
        ),
        CheckConstraint(
            "jsonb_typeof(allergens) = 'array'",
            name="user_allergens_is_array",
        ),
    )
