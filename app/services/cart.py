
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.guardrails.commerce import (
    CommerceConstraints,
    validate_conversation_dish,
    validate_conversation_total,
)

from app.models import (
    Cart,
    CartItem,
    Dish,
    Restaurant,
    User,
)

from app.guardrails.dietary import check_dish_safety
from app.services.delivery import estimate_delivery


class CartError(ValueError):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.status_code = status_code


def get_or_create_cart(
    db: Session,
    user: User,
) -> Cart:

    # Serialize cart changes for the same user.
    db.execute(
        select(User)
        .where(User.id == user.id)
        .with_for_update()
        .execution_options(populate_existing=True)
    ).scalar_one()

    cart = db.scalar(
        select(Cart).where(
            Cart.user_id == user.id
        )
    )

    if cart is None:
        cart = Cart(user_id=user.id)
        db.add(cart)
        db.flush()

    return cart


def calculate_subtotal(cart: Cart) -> Decimal:

    return sum(
        (
            item.dish.price * item.quantity
            for item in cart.items
        ),
        Decimal("0.00"),
    )



def validate_dish(
    db: Session,
    user: User,
    dish: Dish,
    constraints: CommerceConstraints | None = None,
):

    restaurant = db.get(
        Restaurant,
        dish.restaurant_id,
    )

    if restaurant is None:
        raise CartError(
            "Restaurant not found", 404
        )

    if restaurant.city != user.city:
        raise CartError(
            "Restaurant is outside your city"
        )

    if not restaurant.is_open:
        raise CartError(
            "Restaurant is currently closed"
        )

    safe, reasons = check_dish_safety(
        dish,
        user,
    )

    if not safe:
        raise CartError(
            "; ".join(reasons)
        )

    if constraints is not None:

        try:

            validate_conversation_dish(
                user,
                dish,
                restaurant,
                constraints,
            )

        except ValueError as exc:

            raise CartError(str(exc)) from exc

    return restaurant




def validate_cart(
    db: Session,
    user: User,
    cart: Cart,
    constraints: CommerceConstraints | None = None,
):

    for item in cart.items:

        validate_dish(
            db,
            user,
            item.dish,
            constraints,
        )

    subtotal = calculate_subtotal(cart)

    if subtotal > user.budget:

        raise CartError(
            f"Cart total Rs. {subtotal} exceeds "
            f"your budget of Rs. {user.budget}"
        )

    if constraints is not None:

        try:

            validate_conversation_total(
                subtotal,
                constraints,
            )

        except ValueError as exc:

            raise CartError(str(exc)) from exc



def serialize_cart(
    db: Session,
    user: User,
    cart: Cart,
) -> dict:

    items = []
    warnings = []
    delivery_times = []

    subtotal = calculate_subtotal(cart)

    for item in cart.items:

        dish = item.dish
        restaurant = db.get(
            Restaurant,
            dish.restaurant_id,
        )

        try:
            validate_dish(db, user, dish)
        except CartError as exc:
            warnings.append(
                f"{dish.name}: {exc}"
            )

        delivery = estimate_delivery(
            restaurant.city,
            restaurant.lat,
            restaurant.lng,
            dish.prep_minutes,
        )

        delivery_times.append(
            delivery["eta_minutes"]
        )

        items.append({
            "dish_id": dish.id,
            "name": dish.name,
            "restaurant_id": restaurant.id,
            "restaurant_name": restaurant.name,
            "quantity": item.quantity,
            "unit_price": float(dish.price),
            "line_total": float(
                dish.price * item.quantity
            ),
            "veg_type": dish.veg_type,
            "allergens": dish.allergens,
            "eta_minutes": delivery["eta_minutes"],
        })

    if subtotal > user.budget:
        warnings.append("Cart exceeds user budget")

    return {
        "cart_id": str(cart.id),
        "version": cart.version,
        "items": items,
        "item_count": sum(
            item.quantity for item in cart.items
        ),
        "subtotal": float(subtotal),
        "delivery_fee": 0.0,
        "total": float(subtotal),
        "budget": float(user.budget),
        "remaining_budget": float(
            user.budget - subtotal
        ),
        "currency": "INR",
        "eta_minutes": max(
            delivery_times,
            default=0,
        ),
        "warnings": warnings,
        "can_checkout": bool(items) and not warnings,
    }


def view_cart(
    db: Session,
    user: User,
) -> dict:

    cart = get_or_create_cart(db, user)

    result = serialize_cart(db, user, cart)

    db.commit()

    return result



def add_to_cart(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int = 1,
    constraints: CommerceConstraints | None = None,
) -> dict:

    if type(quantity) is not int or not 1 <= quantity <= 20:
        raise CartError("Invalid quantity")

    cart = get_or_create_cart(db, user)

    dish = db.get(Dish, dish_id)

    if dish is None:
        raise CartError("Dish not found", 404)

    validate_dish(
        db,
        user,
        dish,
        constraints,
    )

    existing = next(
        (
            item for item in cart.items
            if item.dish_id == dish_id
        ),
        None,
    )

    if existing:

        new_quantity = (
            existing.quantity + quantity
        )

        if new_quantity > 20:
            raise CartError(
                "Maximum quantity is 20 per dish"
            )

        existing.quantity = new_quantity

    else:

        cart.items.append(
            CartItem(
                dish_id=dish_id,
                dish=dish,
                quantity=quantity,
            )
        )

    validate_cart(
        db,
        user,
        cart,
        constraints,
    )

    cart.version += 1

    db.flush()

    result = serialize_cart(
        db,
        user,
        cart,
    )

    db.commit()

    return result




def update_cart_item(
    db: Session,
    user: User,
    dish_id: str,
    quantity: int,
    constraints: CommerceConstraints | None = None,
) -> dict:

    if type(quantity) is not int or not 1 <= quantity <= 20:
        raise CartError("Invalid quantity")

    cart = get_or_create_cart(db, user)

    item = next(
        (
            item for item in cart.items
            if item.dish_id == dish_id
        ),
        None,
    )

    if item is None:
        raise CartError(
            "Dish not found in your cart",
            404,
        )

    old_quantity = item.quantity

    item.quantity = quantity

    if quantity > old_quantity:

        validate_cart(
            db,
            user,
            cart,
            constraints,
        )

    if quantity != old_quantity:

        cart.version += 1

    db.flush()

    result = serialize_cart(
        db,
        user,
        cart,
    )

    db.commit()

    return result


def remove_cart_item(
    db: Session,
    user: User,
    dish_id: str,
) -> dict:

    cart = get_or_create_cart(db, user)

    item = next(
        (
            item for item in cart.items
            if item.dish_id == dish_id
        ),
        None,
    )

    if item is None:
        raise CartError(
            "Dish not found in your cart",
            404,
        )

    cart.items.remove(item)

    cart.version += 1

    db.flush()

    result = serialize_cart(db, user, cart)

    db.commit()

    return result


def clear_cart(
    db: Session,
    user: User,
) -> dict:

    cart = get_or_create_cart(db, user)

    if cart.items:
        cart.items.clear()
        cart.version += 1

    db.flush()

    result = serialize_cart(db, user, cart)

    db.commit()

    return result
