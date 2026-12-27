
from sqlalchemy import (
    String,
    Text,
    Float,
    Boolean,
    Integer,
    CheckConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[str] = mapped_column(
        String(10), primary_key=True
    )

    name: Mapped[str] = mapped_column(String(255))
    city: Mapped[str] = mapped_column(
        String(100), index=True
    )
    cuisine: Mapped[str] = mapped_column(
        String(100), index=True
    )

    description: Mapped[str] = mapped_column(Text)

    lat: Mapped[float] = mapped_column(Float)
    lng: Mapped[float] = mapped_column(Float)
    rating: Mapped[float] = mapped_column(Float)

    open_hours: Mapped[str] = mapped_column(String(50))
    is_open: Mapped[bool] = mapped_column(
        Boolean, index=True
    )
    price_band: Mapped[int] = mapped_column(Integer)

    dishes = relationship(
        "Dish",
        back_populates="restaurant",
    )

    __table_args__ = (
        CheckConstraint(
            "price_band BETWEEN 1 AND 4",
            name="valid_price_band",
        ),
        CheckConstraint(
            "rating BETWEEN 0 AND 5",
            name="valid_restaurant_rating",
        ),
        CheckConstraint(
            "lat BETWEEN -90 AND 90",
            name="valid_latitude",
        ),
        CheckConstraint(
            "lng BETWEEN -180 AND 180",
            name="valid_longitude",
        ),
    )
