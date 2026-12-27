
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.guardrails.commerce import (
    CommerceConstraints,
)

from app.models import (
    User,
    Order,
    OrderItem,
    OrderConfirmation,
)

from app.services.cart import (
    get_or_create_cart,
    validate_cart,
    serialize_cart,
)

from app.simulator.order_status import (
    calculate_order_status,
)


CONFIRMATION_EXPIRY_MINUTES = 5
HIGH_VALUE_THRESHOLD = Decimal("2000.00")


class OrderError(ValueError):

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


def utc_now():
    return datetime.now(timezone.utc)


def build_snapshot(db, user, cart, constraints: CommerceConstraints | None = None,):

    summary = serialize_cart(db, user, cart)

    return {
        "items": sorted(
            summary["items"],
            key=lambda item: item["dish_id"],
        ),
        "subtotal": summary["subtotal"],
        "delivery_fee": summary["delivery_fee"],
        "total": summary["total"],
        "eta_minutes": summary["eta_minutes"],
        "city": user.city,
        "address": user.address,
        "diet": user.diet,
        "allergens": sorted(user.allergens or []),
        "budget": str(user.budget),
        "conversation_constraints": (
            constraints.model_dump(mode="json")
            if constraints is not None
            else None
        ),
    }


def preview_order(
    db: Session,
    user: User,
    constraints: CommerceConstraints | None = None,
) -> dict:

    cart = get_or_create_cart(db, user)

    if not cart.items:
        raise OrderError("Your cart is empty")

    validate_cart(db, user, cart, constraints,)

    snapshot = build_snapshot(db, user, cart, constraints,)

    total = Decimal(str(snapshot["total"]))

    confirmation = OrderConfirmation(
        user_id=user.id,
        cart_id=cart.id,
        cart_version=cart.version,
        total=total,
        snapshot=snapshot,
        requires_extra_confirmation=(
            total > HIGH_VALUE_THRESHOLD
        ),
        used=False,
        expires_at=(
            utc_now()
            + timedelta(
                minutes=CONFIRMATION_EXPIRY_MINUTES
            )
        ),
    )

    db.add(confirmation)
    db.flush()

    result = {
        "confirmation_id": str(confirmation.id),
        "cart_version": cart.version,
        **snapshot,
        "currency": "INR",
        "requires_confirmation": True,
        "requires_extra_confirmation": (
            confirmation.requires_extra_confirmation
        ),
        "expires_at": (
            confirmation.expires_at.isoformat()
        ),
        "message": (
            "Review your order and explicitly "
            "confirm before placing it."
        ),
    }

    db.commit()

    return result


def serialize_order(order: Order) -> dict:

    return {
        "order_id": str(order.id),
        "status": order.status,
        "items": [
            {
                "dish_id": item.dish_id,
                "name": item.dish_name,
                "restaurant_id": item.restaurant_id,
                "restaurant_name": item.restaurant_name,
                "quantity": item.quantity,
                "unit_price": float(item.unit_price),
                "line_total": float(item.line_total),
                "veg_type": item.veg_type,
                "allergens": item.allergens,
            }
            for item in order.items
        ],
        "subtotal": float(order.subtotal),
        "delivery_fee": float(order.delivery_fee),
        "total": float(order.total),
        "currency": "INR",
        "city": order.city,
        "delivery_address": order.delivery_address,
        "eta_minutes": order.eta_minutes,
        "created_at": order.created_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
        "cancelled_at": (
            order.cancelled_at.isoformat()
            if order.cancelled_at
            else None
        ),
        "can_cancel": order.status in {
            "PLACED",
            "ACCEPTED",
        },
    }


def place_order(
    db: Session,
    user: User,
    confirmation_id: UUID,
    confirmed: bool,
    extra_confirmed: bool = False,
    constraints: CommerceConstraints | None = None,
) -> dict:

    if confirmed is not True:
        raise OrderError(
            "Explicit order confirmation is required"
        )

    # Lock the user and cart transaction.
    cart = get_or_create_cart(db, user)

    confirmation = db.scalar(
        select(OrderConfirmation)
        .where(
            OrderConfirmation.id == confirmation_id,
            OrderConfirmation.user_id == user.id,
        )
        .with_for_update()
    )

    if confirmation is None:
        raise OrderError(
            "Confirmation not found", 404
        )

    if confirmation.used:
        raise OrderError(
            "Confirmation has already been used",
            409,
        )

    if confirmation.expires_at <= utc_now():
        raise OrderError(
            "Confirmation expired. Preview again.",
            409,
        )

    if (
        confirmation.cart_id != cart.id
        or confirmation.cart_version != cart.version
    ):
        raise OrderError(
            "Cart changed. Preview again.",
            409,
        )

    if not cart.items:
        raise OrderError("Your cart is empty")

    # Final deterministic safety checks.
    validate_cart(db, user, cart, constraints,)

    snapshot = build_snapshot(db, user, cart, constraints,)

    total = Decimal(str(snapshot["total"]))

    if (
        total != confirmation.total
        or snapshot != confirmation.snapshot
    ):
        raise OrderError(
            "Order details changed. Preview again.",
            409,
        )

    if (
        confirmation.requires_extra_confirmation
        or total > HIGH_VALUE_THRESHOLD
    ) and extra_confirmed is not True:

        raise OrderError(
            "Orders above Rs. 2000 require "
            "additional confirmation"
        )

    order = Order(
        user_id=user.id,
        confirmation_id=confirmation.id,
        status="PLACED",
        subtotal=Decimal(
            str(snapshot["subtotal"])
        ),
        delivery_fee=Decimal(
            str(snapshot["delivery_fee"])
        ),
        total=total,
        city=user.city,
        delivery_address=user.address,
        eta_minutes=snapshot["eta_minutes"],
    )

    for item in snapshot["items"]:

        order.items.append(
            OrderItem(
                dish_id=item["dish_id"],
                dish_name=item["name"],
                restaurant_id=item["restaurant_id"],
                restaurant_name=item["restaurant_name"],
                quantity=item["quantity"],
                unit_price=Decimal(
                    str(item["unit_price"])
                ),
                line_total=Decimal(
                    str(item["line_total"])
                ),
                veg_type=item["veg_type"],
                allergens=item["allergens"],
            )
        )

    db.add(order)

    # Consume confirmation and empty the cart
    # within the same database transaction.
    confirmation.used = True
    cart.items.clear()
    cart.version += 1

    db.flush()
    db.refresh(order)

    result = serialize_order(order)

    db.commit()

    return result


def get_owned_order(
    db: Session,
    user: User,
    order_id: UUID,
) -> Order:

    order = db.scalar(
        select(Order)
        .where(
            Order.id == order_id,
            Order.user_id == user.id,
        )
        .with_for_update()
    )

    if order is None:
        raise OrderError("Order not found", 404)

    return order


def refresh_order_status(order: Order):

    order.status = calculate_order_status(
        order.created_at,
        order.eta_minutes,
        order.status,
    )


def track_order(
    db: Session,
    user: User,
    order_id: UUID,
) -> dict:

    order = get_owned_order(
        db, user, order_id
    )

    refresh_order_status(order)

    db.flush()
    db.refresh(order)

    result = serialize_order(order)

    db.commit()

    return result


def cancel_order(
    db: Session,
    user: User,
    order_id: UUID,
) -> dict:

    order = get_owned_order(
        db, user, order_id
    )

    refresh_order_status(order)

    if order.status == "CANCELLED":

        result = serialize_order(order)
        db.commit()

        return result

    if order.status not in {
        "PLACED",
        "ACCEPTED",
    }:
        raise OrderError(
            f"Cannot cancel order in "
            f"{order.status} status",
            409,
        )

    order.status = "CANCELLED"
    order.cancelled_at = utc_now()

    db.flush()
    db.refresh(order)

    result = serialize_order(order)

    db.commit()

    return result
