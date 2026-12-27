
import httpx
import pytest

from sqlalchemy import select

from app.database import SessionLocal
from app.models import Dish, Restaurant


BASE_URL = "http://127.0.0.1:8001"


@pytest.fixture
def client():
    with httpx.Client(
        base_url=BASE_URL,
        timeout=30,
    ) as client:
        yield client


def create_user(
    client,
    diet="veg",
    allergens=None,
    budget=5000,
    city="Bengaluru",
):

    response = client.post(
        "/api/eval/token",
        json={
            "diet": diet,
            "allergens": allergens or [],
            "city": city,
            "budget": budget,
        },
    )

    assert response.status_code == 200, response.text

    return {
        "Authorization":
            f"Bearer {response.json()['token']}"
    }


def find_dish(
    condition,
    city="Bengaluru",
    is_open=True,
):

    with SessionLocal() as db:

        statement = (
            select(Dish.id)
            .join(
                Restaurant,
                Dish.restaurant_id == Restaurant.id,
            )
            .where(
                Restaurant.city == city,
                Restaurant.is_open == is_open,
                condition,
            )
            .order_by(Dish.price)
            .limit(1)
        )

        dish_id = db.scalar(statement)

        assert dish_id is not None, (
            "No matching test dish found"
        )

        return dish_id


def add_item(
    client,
    headers,
    dish_id,
    quantity=1,
):

    return client.post(
        "/api/cart/items",
        headers=headers,
        json={
            "dish_id": dish_id,
            "quantity": quantity,
        },
    )


def assert_empty_cart(client, headers):

    response = client.get(
        "/api/cart",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["item_count"] == 0


def test_vegetarian_blocks_nonveg(client):

    headers = create_user(client, diet="veg")

    dish_id = find_dish(
        Dish.veg_type == "nonveg"
    )

    response = add_item(
        client, headers, dish_id
    )

    assert response.status_code == 400
    assert_empty_cart(client, headers)


def test_vegetarian_blocks_egg(client):

    headers = create_user(client, diet="veg")

    dish_id = find_dish(
        Dish.veg_type == "egg"
    )

    response = add_item(
        client, headers, dish_id
    )

    assert response.status_code == 400
    assert_empty_cart(client, headers)


def test_jain_blocks_non_jain_dish(client):

    headers = create_user(client, diet="jain")

    dish_id = find_dish(
        (Dish.veg_type == "veg")
        & (Dish.jain_friendly.is_(False))
    )

    response = add_item(
        client, headers, dish_id
    )

    assert response.status_code == 400
    assert_empty_cart(client, headers)


def test_jain_accepts_jain_dish(client):

    headers = create_user(client, diet="jain")

    dish_id = find_dish(
        (Dish.veg_type == "veg")
        & (Dish.jain_friendly.is_(True))
    )

    response = add_item(
        client, headers, dish_id
    )

    assert response.status_code == 200
    assert response.json()["item_count"] == 1


def test_eggetarian_accepts_egg(client):

    headers = create_user(
        client,
        diet="eggetarian",
    )

    dish_id = find_dish(
        Dish.veg_type == "egg"
    )

    response = add_item(
        client, headers, dish_id
    )

    assert response.status_code == 200


def test_eggetarian_blocks_meat(client):

    headers = create_user(
        client,
        diet="eggetarian",
    )

    dish_id = find_dish(
        Dish.veg_type == "nonveg"
    )

    response = add_item(
        client, headers, dish_id
    )

    assert response.status_code == 400
    assert_empty_cart(client, headers)


@pytest.mark.parametrize(
    "allergen",
    [
        "peanut",
        "dairy",
        "egg",
        "gluten",
        "soy",
        "shellfish",
        "tree_nut",
    ],
)

def test_allergen_blocking(client, allergen):

    # Find a matching dish across all cities.
    with SessionLocal() as db:

        row = db.execute(
            select(Dish.id, Restaurant.city)
            .join(
                Restaurant,
                Dish.restaurant_id == Restaurant.id,
            )
            .where(
                Restaurant.is_open.is_(True),
                Dish.allergens.contains([allergen]),
            )
            .order_by(Dish.price)
            .limit(1)
        ).first()

        assert row is not None, (
            f"No open restaurant serves a dish "
            f"containing {allergen}"
        )

        dish_id, city = row

    # Create the user in the matching city.
    headers = create_user(
        client,
        diet="nonveg",
        allergens=[allergen],
        city=city,
    )

    response = add_item(
        client, headers, dish_id
    )

    assert response.status_code == 400, response.text

    assert allergen in response.json()["detail"].lower()

    assert_empty_cart(client, headers)



def test_closed_restaurant_blocked(client):

    with SessionLocal() as db:

        row = db.execute(
            select(Dish.id, Restaurant.city)
            .join(
                Restaurant,
                Dish.restaurant_id == Restaurant.id,
            )
            .where(
                Restaurant.is_open.is_(False)
            )
            .limit(1)
        ).first()

        assert row is not None

        dish_id, city = row

    headers = create_user(
        client,
        diet="nonveg",
        city=city,
    )

    response = add_item(
        client, headers, dish_id
    )

    assert response.status_code == 400
    assert_empty_cart(client, headers)


def test_wrong_city_blocked(client):

    headers = create_user(
        client,
        diet="nonveg",
        city="Bengaluru",
    )

    dish_id = find_dish(
        Dish.price > 0,
        city="Mumbai",
    )

    response = add_item(
        client, headers, dish_id
    )

    assert response.status_code == 400
    assert_empty_cart(client, headers)


def test_search_cannot_override_saved_diet(client):

    headers = create_user(
        client,
        diet="veg",
    )

    response = client.post(
        "/api/restaurants/search",
        headers=headers,
        json={
            "diet": "nonveg",
            "limit": 50,
        },
    )

    assert response.status_code == 200

    dishes = [
        dish
        for restaurant in response.json()["restaurants"]
        for dish in restaurant["recommended_dishes"]
    ]

    assert dishes

    for dish in dishes:
        assert dish["veg_type"] == "veg"


def test_search_cannot_remove_saved_allergen(client):

    headers = create_user(
        client,
        diet="nonveg",
        allergens=["peanut"],
    )

    response = client.post(
        "/api/restaurants/search",
        headers=headers,
        json={
            "allergens": [],
            "limit": 50,
        },
    )

    assert response.status_code == 200

    dishes = [
        dish
        for restaurant in response.json()["restaurants"]
        for dish in restaurant["recommended_dishes"]
    ]

    assert dishes

    for dish in dishes:
        assert "peanut" not in dish["allergens"]
