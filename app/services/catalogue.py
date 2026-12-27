
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Restaurant, Dish, User
from app.schemas.commerce import SearchRequest
from app.guardrails.dietary import check_dish_safety
from app.services.delivery import estimate_delivery


def serialize_restaurant(
    restaurant: Restaurant,
) -> dict:

    return {
        "id": restaurant.id,
        "name": restaurant.name,
        "city": restaurant.city,
        "cuisine": restaurant.cuisine,
        "rating": restaurant.rating,
        "is_open": restaurant.is_open,
        "open_hours": restaurant.open_hours,
        "price_band": restaurant.price_band,
    }


def serialize_dish(
    dish: Dish,
    restaurant: Restaurant,
    user: User,
) -> dict:

    delivery = estimate_delivery(
        user.city,
        restaurant.lat,
        restaurant.lng,
        dish.prep_minutes,
    )

    return {
        "id": dish.id,
        "restaurant_id": restaurant.id,
        "restaurant_name": restaurant.name,
        "name": dish.name,
        "veg_type": dish.veg_type,
        "jain_friendly": dish.jain_friendly,
        "spice_level": dish.spice_level,
        "allergens": dish.allergens,
        "price": float(dish.price),
        "rating": dish.rating,
        **delivery,
    }


def find_matching_dishes(
    db: Session,
    user: User,
    filters: SearchRequest,
    restaurant_id: str | None = None,
) -> list[dict]:

    statement = (
        select(Dish, Restaurant)
        .join(
            Restaurant,
            Dish.restaurant_id == Restaurant.id,
        )
        .where(
            Restaurant.city == user.city,
            Restaurant.is_open.is_(True),
            Restaurant.rating >= filters.min_rating,
            Dish.spice_level >= filters.min_spice,
            Dish.spice_level <= filters.max_spice,
        )
    )

    if restaurant_id:
        statement = statement.where(
            Restaurant.id == restaurant_id
        )

    if filters.cuisine:
        statement = statement.where(
            Restaurant.cuisine.ilike(
                f"%{filters.cuisine}%"
            )
        )

    budget = user.budget

    if filters.max_price is not None:
        budget = min(budget, filters.max_price)

    statement = statement.where(
        Dish.price <= budget
    )

    rows = db.execute(statement).all()

    results = []
    query = (filters.query or "").strip().lower()

    for dish, restaurant in rows:

        if query:
            searchable = " ".join([
                dish.name,
                restaurant.name,
                restaurant.cuisine,
            ]).lower()

            if query not in searchable:
                continue

        safe, reasons = check_dish_safety(
            dish,
            user,
            requested_diet=filters.diet,
            extra_allergens=filters.allergens,
        )

        if not safe:
            continue

        item = serialize_dish(
            dish, restaurant, user
        )

        if (
            filters.max_eta is not None
            and item["eta_minutes"] > filters.max_eta
        ):
            continue

        results.append({
            "restaurant": serialize_restaurant(
                restaurant
            ),
            "dish": item,
        })

    if filters.sort_by == "price":
        results.sort(
            key=lambda x: (
                x["dish"]["price"],
                -x["dish"]["rating"],
            )
        )

    elif filters.sort_by == "eta":
        results.sort(
            key=lambda x: (
                x["dish"]["eta_minutes"],
                -x["dish"]["rating"],
            )
        )

    else:
        results.sort(
            key=lambda x: (
                -x["restaurant"]["rating"],
                -x["dish"]["rating"],
                x["dish"]["eta_minutes"],
            )
        )

    return results


def search_restaurants(
    db: Session,
    user: User,
    filters: SearchRequest,
) -> dict:

    matches = find_matching_dishes(
        db, user, filters
    )

    grouped = {}

    for match in matches:

        restaurant = match["restaurant"]
        dish = match["dish"]

        rid = restaurant["id"]

        if rid not in grouped:
            grouped[rid] = {
                **restaurant,
                "matching_dish_count": 0,
                "recommended_dishes": [],
            }

        group = grouped[rid]
        group["matching_dish_count"] += 1

        if len(group["recommended_dishes"]) < 3:
            group["recommended_dishes"].append(
                dish
            )

    restaurants = list(grouped.values())

    return {
        "city": user.city,
        "diet": user.diet,
        "allergens": sorted(
            set(user.allergens or [])
            | set(filters.allergens)
        ),
        "total_restaurants": len(restaurants),
        "total_matching_dishes": len(matches),
        "restaurants": restaurants[:filters.limit],
    }


def get_menu(
    db: Session,
    user: User,
    restaurant_id: str,
    filters: SearchRequest,
) -> dict:

    restaurant = db.get(
        Restaurant, restaurant_id
    )

    if (
        restaurant is None
        or restaurant.city != user.city
    ):
        raise ValueError("Restaurant not found")

    matches = find_matching_dishes(
        db,
        user,
        filters,
        restaurant_id=restaurant_id,
    )

    return {
        "restaurant": serialize_restaurant(
            restaurant
        ),
        "total_matching_dishes": len(matches),
        "dishes": [
            match["dish"]
            for match in matches[:filters.limit]
        ],
    }
