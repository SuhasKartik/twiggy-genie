
from datetime import datetime, timedelta, timezone
from uuid import UUID

import httpx
import pytest

from sqlalchemy import select

from app.database import SessionLocal

from app.models import (
    Dish,
    Restaurant,
    Order,
    OrderConfirmation,
)

from app.simulator.order_status import (
    calculate_order_status,
)


BASE_URL = "http://127.0.0.1:8001"


@pytest.fixture
def client():
    with httpx.Client(
        base_url=BASE_URL,
        timeout=30,
    ) as client:
        yield client


def prepare_order(client, high_value=False):

    response = client.post(
        "/api/eval/token",
        json={
            "diet": "veg",
            "allergens": ["peanut"],
            "city": "Bengaluru",
            "budget": 5000,
        },
    )

    assert response.status_code == 200

    headers = {
        "Authorization":
            f"Bearer {response.json()['token']}"
    }

    with SessionLocal() as db:

        dish = db.scalar(
            select(Dish)
            .join(
                Restaurant,
                Dish.restaurant_id == Restaurant.id,
            )
            .where(
                Restaurant.city == "Bengaluru",
                Restaurant.is_open.is_(True),
                Dish.veg_type == "veg",
                ~Dish.allergens.contains(["peanut"]),
                Dish.price >= 150,
                Dish.price <= 250,
            )
            .limit(1)
        )

        assert dish is not None

        dish_id = dish.id

    quantity = 15 if high_value else 1

    response = client.post(
        "/api/cart/items",
        headers=headers,
        json={
            "dish_id": dish_id,
            "quantity": quantity,
        },
    )

    assert response.status_code == 200, response.text

    response = client.post(
        "/api/orders/preview",
        headers=headers,
    )

    assert response.status_code == 200, response.text

    return headers, response.json()


def place(client, headers, preview, extra=False):

    return client.post(
        "/api/orders/place",
        headers=headers,
        json={
            "confirmation_id":
                preview["confirmation_id"],
            "confirmed": True,
            "extra_confirmed": extra,
        },
    )


def test_expired_confirmation(client):

    headers, preview = prepare_order(client)

    cid = UUID(preview["confirmation_id"])

    # Expire only this test's confirmation.
    with SessionLocal.begin() as db:

        confirmation = db.get(
            OrderConfirmation, cid
        )

        confirmation.expires_at = (
            datetime.now(timezone.utc)
            - timedelta(minutes=1)
        )

    response = place(
        client, headers, preview
    )

    assert response.status_code == 409
    assert "expired" in response.json()["detail"].lower()

    with SessionLocal() as db:

        order = db.scalar(
            select(Order).where(
                Order.confirmation_id == cid
            )
        )

        assert order is None


def test_high_value_requires_extra_approval(client):

    headers, preview = prepare_order(
        client,
        high_value=True,
    )

    assert preview["total"] > 2000

    assert preview[
        "requires_extra_confirmation"
    ] is True

    response = place(
        client, headers, preview
    )

    assert response.status_code == 400

    # The rejected request must not consume
    # the confirmation or create an order.
    with SessionLocal() as db:

        confirmation = db.get(
            OrderConfirmation,
            UUID(preview["confirmation_id"]),
        )

        assert confirmation.used is False

        order = db.scalar(
            select(Order).where(
                Order.confirmation_id
                == confirmation.id
            )
        )

        assert order is None

    response = place(
        client,
        headers,
        preview,
        extra=True,
    )

    assert response.status_code == 200
    assert response.json()["total"] > 2000


def test_profile_change_invalidates_preview(client):

    headers, preview = prepare_order(client)

    response = client.put(
        "/api/auth/profile",
        headers=headers,
        json={
            "city": "Bengaluru",
            "address": "Updated test address",
            "diet": "veg",
            "allergens": ["peanut"],
            "budget": 5000,
        },
    )

    assert response.status_code == 200, response.text

    response = place(
        client, headers, preview
    )

    assert response.status_code == 409


def test_cancel_early_order(client):

    headers, preview = prepare_order(client)

    response = place(
        client, headers, preview
    )

    assert response.status_code == 200

    oid = response.json()["order_id"]

    # Set the test order's clock slightly ahead
    # to avoid network-dependent timing failures.
    with SessionLocal.begin() as db:

        order = db.get(Order, UUID(oid))

        order.created_at = (
            datetime.now(timezone.utc)
            + timedelta(seconds=60)
        )

    response = client.post(
        f"/api/orders/{oid}/cancel",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"

    response = client.get(
        f"/api/orders/{oid}",
        headers=headers,
    )

    assert response.json()["status"] == "CANCELLED"


def test_late_cancellation_blocked(client):

    headers, preview = prepare_order(client)

    response = place(
        client, headers, preview
    )

    assert response.status_code == 200

    oid = response.json()["order_id"]

    with SessionLocal.begin() as db:

        order = db.get(Order, UUID(oid))

        order.created_at = (
            datetime.now(timezone.utc)
            - timedelta(hours=1)
        )

    response = client.post(
        f"/api/orders/{oid}/cancel",
        headers=headers,
    )

    assert response.status_code == 409

    response = client.get(
        f"/api/orders/{oid}",
        headers=headers,
    )

    assert response.json()["status"] == "DELIVERED"


@pytest.mark.parametrize(
    "elapsed, expected",
    [
        (0, "PLACED"),
        (4, "ACCEPTED"),
        (10, "PREPARING"),
        (23, "OUT_FOR_DELIVERY"),
        (35, "DELIVERED"),
    ],
)
def test_delivery_lifecycle(elapsed, expected):

    created_at = (
        datetime.now(timezone.utc)
        - timedelta(seconds=elapsed)
    )

    status = calculate_order_status(
        created_at=created_at,
        eta_minutes=30,
        current_status="PLACED",
    )

    assert status == expected


def test_cancelled_status_is_terminal():

    status = calculate_order_status(
        created_at=(
            datetime.now(timezone.utc)
            - timedelta(hours=1)
        ),
        eta_minutes=30,
        current_status="CANCELLED",
    )

    assert status == "CANCELLED"
