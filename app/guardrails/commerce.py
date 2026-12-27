
from decimal import Decimal

from pydantic import BaseModel, Field

from app.schemas.auth import Diet
from app.guardrails.dietary import (
    check_dish_safety,
)
from app.services.delivery import (
    estimate_delivery,
)


class CommerceConstraints(BaseModel):

    diet: Diet | None = None

    allergens: list[str] = Field(
        default_factory=list
    )

    max_price: Decimal | None = Field(
        default=None,
        gt=0,
    )

    max_eta: int | None = Field(
        default=None,
        gt=0,
    )


def validate_conversation_dish(
    user,
    dish,
    restaurant,
    constraints: CommerceConstraints,
):

    safe, reasons = check_dish_safety(
        dish,
        user,
        requested_diet=constraints.diet,
        extra_allergens=constraints.allergens,
    )

    if not safe:

        raise ValueError(
            "; ".join(reasons)
        )

    if constraints.max_price is not None:

        if dish.price > constraints.max_price:

            raise ValueError(
                "Dish exceeds conversation budget"
            )

    if constraints.max_eta is not None:

        delivery = estimate_delivery(
            user.city,
            restaurant.lat,
            restaurant.lng,
            dish.prep_minutes,
        )

        if (
            delivery["eta_minutes"]
            > constraints.max_eta
        ):

            raise ValueError(
                "Dish exceeds requested "
                "delivery time"
            )


def validate_conversation_total(
    subtotal: Decimal,
    constraints: CommerceConstraints,
):

    if constraints.max_price is None:
        return

    if subtotal > constraints.max_price:

        raise ValueError(
            f"Cart total Rs. {subtotal} exceeds "
            f"conversation budget of "
            f"Rs. {constraints.max_price}"
        )
