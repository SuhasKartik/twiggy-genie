
from datetime import datetime
from decimal import Decimal
from uuid import UUID, uuid4

from sqlalchemy import (
    String,
    Integer,
    Numeric,
    Boolean,
    DateTime,
    ForeignKey,
    CheckConstraint,
    func,
)

from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class OrderConfirmation(Base):
    __tablename__ = "order_confirmations"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4,
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    cart_id: Mapped[UUID] = mapped_column(
        ForeignKey("carts.id", ondelete="CASCADE"),
        index=True,
    )

    cart_version: Mapped[int] = mapped_column(
        Integer,
    )

    total: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
    )

    snapshot: Mapped[dict] = mapped_column(
        JSONB,
    )

    requires_extra_confirmation: Mapped[bool] = (
        mapped_column(Boolean, default=False)
    )

    used: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
    )

    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    __table_args__ = (
        CheckConstraint(
            "total > 0",
            name="positive_confirmation_total",
        ),
        CheckConstraint(
            "cart_version >= 1",
            name="valid_confirmation_cart_version",
        ),
    )


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4,
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id"),
        index=True,
    )

    confirmation_id: Mapped[UUID] = mapped_column(
        ForeignKey("order_confirmations.id"),
        unique=True,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="PLACED",
        index=True,
    )

    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
    )

    delivery_fee: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
        default=Decimal("0.00"),
    )

    total: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
    )

    city: Mapped[str] = mapped_column(
        String(100),
    )

    delivery_address: Mapped[str] = mapped_column(
        String,
    )

    eta_minutes: Mapped[int] = mapped_column(
        Integer,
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

    cancelled_at: Mapped[datetime | None] = (
        mapped_column(
            DateTime(timezone=True),
            nullable=True,
        )
    )

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
    )

    __table_args__ = (
        CheckConstraint(
            "status IN ("
            "'PLACED', "
            "'ACCEPTED', "
            "'PREPARING', "
            "'OUT_FOR_DELIVERY', "
            "'DELIVERED', "
            "'CANCELLED'"
            ")",
            name="valid_order_status",
        ),
        CheckConstraint(
            "total > 0",
            name="positive_order_total",
        ),
        CheckConstraint(
            "subtotal > 0 AND delivery_fee >= 0",
            name="valid_order_amounts",
        ),
        CheckConstraint(
            "total = subtotal + delivery_fee",
            name="valid_order_total",
        ),
        CheckConstraint(
            "eta_minutes > 0",
            name="positive_order_eta",
        ),
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid4,
    )

    order_id: Mapped[UUID] = mapped_column(
        ForeignKey("orders.id", ondelete="CASCADE"),
        index=True,
    )

    dish_id: Mapped[str] = mapped_column(
        String(10),
    )

    dish_name: Mapped[str] = mapped_column(
        String(255),
    )

    restaurant_id: Mapped[str] = mapped_column(
        String(10),
    )

    restaurant_name: Mapped[str] = mapped_column(
        String(255),
    )

    quantity: Mapped[int] = mapped_column(
        Integer,
    )

    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
    )

    line_total: Mapped[Decimal] = mapped_column(
        Numeric(10, 2),
    )

    veg_type: Mapped[str] = mapped_column(
        String(20),
    )

    allergens: Mapped[list] = mapped_column(
        JSONB,
        default=list,
    )

    order = relationship(
        "Order",
        back_populates="items",
    )

    __table_args__ = (
        CheckConstraint(
            "quantity BETWEEN 1 AND 20",
            name="valid_order_item_quantity",
        ),
        CheckConstraint(
            "unit_price > 0",
            name="positive_order_item_price",
        ),
        CheckConstraint(
            "line_total = unit_price * quantity",
            name="valid_order_item_total",
        ),
    )
