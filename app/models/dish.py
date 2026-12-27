
from decimal import Decimal

from sqlalchemy import (
    String,
    Integer,
    Boolean,
    Float,
    Numeric,
    ForeignKey,
    CheckConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Dish(Base):
    __tablename__ = "dishes"

    id: Mapped[str] = mapped_column(
        String(10), primary_key=True
    )

    restaurant_id: Mapped[str] = mapped_column(
        ForeignKey("restaurants.id"),
        index=True,
    )

    name: Mapped[str] = mapped_column(String(255))

    veg_type: Mapped[str] = mapped_column(
        String(20), index=True
    )

    jain_friendly: Mapped[bool] = mapped_column(Boolean)
    spice_level: Mapped[int] = mapped_column(Integer)

    allergens: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
    )

    price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2)
    )

    prep_minutes: Mapped[int] = mapped_column(Integer)
    rating: Mapped[float] = mapped_column(Float)

    restaurant = relationship(
        "Restaurant",
        back_populates="dishes",
    )

    __table_args__ = (
        CheckConstraint(
            "veg_type IN ('veg', 'egg', 'nonveg')",
            name="valid_veg_type",
        ),
        CheckConstraint(
            "spice_level BETWEEN 0 AND 5",
            name="valid_spice_level",
        ),
        CheckConstraint(
            "price > 0",
            name="positive_dish_price",
        ),
        CheckConstraint(
            "prep_minutes > 0",
            name="positive_prep_time",
        ),
        CheckConstraint(
            "rating BETWEEN 0 AND 5",
            name="valid_dish_rating",
        ),
        CheckConstraint(
            "jsonb_typeof(allergens) = 'array'",
            name="allergens_is_array",
        ),
    )
