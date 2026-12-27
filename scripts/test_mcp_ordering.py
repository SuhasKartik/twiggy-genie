
import asyncio
import json

from contextlib import asynccontextmanager

import httpx

from mcp import ClientSession
from mcp.client.streamable_http import (
    streamablehttp_client,
)


BASE_URL = "http://127.0.0.1:8001"
MCP_URL = f"{BASE_URL}/mcp"

passed = 0


def success(message):

    global passed

    passed += 1

    print(f"PASS {passed:02d}: {message}")


async def create_user():

    async with httpx.AsyncClient(
        timeout=30
    ) as client:

        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json={
                "city": "Bengaluru",
                "diet": "veg",
                "allergens": ["peanut"],
                "budget": 300,
            },
        )

        response.raise_for_status()

        data = response.json()

        return (
            data.get("access_token")
            or data["token"]
        )


@asynccontextmanager
async def connect(token):

    async with streamablehttp_client(
        MCP_URL,
        headers={
            "Authorization": f"Bearer {token}"
        },
    ) as (read, write, _):

        async with ClientSession(
            read,
            write,
        ) as session:

            await session.initialize()

            yield session


async def call(
    session,
    name,
    arguments=None,
    expect_error=False,
):

    result = await session.call_tool(
        name,
        arguments=arguments or {},
    )

    if expect_error:

        assert result.isError, (
            f"{name} should have failed"
        )

        return result

    assert not result.isError, (
        f"{name} failed: {result.content}"
    )

    for content in result.content:

        if hasattr(content, "text"):

            return json.loads(content.text)

    raise AssertionError(
        f"No JSON result from {name}"
    )


async def main():

    print("=" * 60)
    print("TWIGGY GENIE - MCP ORDERING TEST")
    print("=" * 60)

    token_a = await create_user()
    token_b = await create_user()

    assert token_a != token_b

    success("Two independent users created")

    async with connect(token_a) as a:

        async with connect(token_b) as b:

            # 2. Verify empty cart.
            empty = await call(
                a,
                "view_cart",
            )

            assert empty["item_count"] == 0

            success("Initial cart is empty")

            # 3. Search with user constraints.
            results = await call(
                a,
                "search_restaurants",
                {
                    "diet": "veg",
                    "allergens": ["peanut"],
                    "max_price": 300,
                    "max_eta": 30,
                    "min_spice": 3,
                    "sort_by": "price",
                    "limit": 10,
                },
            )

            restaurants = results["restaurants"]

            assert restaurants

            success("Matching restaurants found")

            # 4. Verify every recommended dish.
            candidates = []

            for restaurant in restaurants:

                for dish in restaurant[
                    "recommended_dishes"
                ]:

                    assert dish["veg_type"] == "veg"

                    assert "peanut" not in (
                        dish["allergens"]
                    )

                    assert dish["price"] <= 300

                    assert dish["eta_minutes"] <= 30

                    assert dish["spice_level"] >= 3

                    candidates.append(dish)

            assert candidates

            success("All search constraints satisfied")

            selected = min(
                candidates,
                key=lambda dish: dish["price"],
            )

            dish_id = selected["id"]

            restaurant_id = selected[
                "restaurant_id"
            ]

            print("\n=== SELECTED DISH ===")

            print(
                json.dumps(
                    selected,
                    indent=2,
                )
            )

            # 5. Retrieve restaurant menu.
            menu = await call(
                a,
                "get_menu",
                {
                    "restaurant_id": restaurant_id,
                    "diet": "veg",
                    "allergens": ["peanut"],
                    "max_price": 300,
                    "max_eta": 30,
                    "min_spice": 3,
                    "limit": 50,
                },
            )

            assert any(
                dish["id"] == dish_id
                for dish in menu["dishes"]
            )

            success("Selected dish verified in menu")

            # 6. Add dish to cart.
            cart = await call(
                a,
                "add_to_cart",
                {
                    "dish_id": dish_id,
                    "quantity": 1,
                },
            )

            assert cart["item_count"] == 1
            assert cart["total"] <= 300

            success("Dish added to cart")

            # 7. Verify cart isolation.
            other_cart = await call(
                b,
                "view_cart",
            )

            assert other_cart["item_count"] == 0

            assert (
                other_cart["cart_id"]
                != cart["cart_id"]
            )

            success("User carts are isolated")

            # 8. Reject over-budget quantity.
            await call(
                a,
                "add_to_cart",
                {
                    "dish_id": dish_id,
                    "quantity": 20,
                },
                expect_error=True,
            )

            success("Over-budget addition rejected")

            # 9. Verify transaction rollback.
            cart = await call(
                a,
                "view_cart",
            )

            assert cart["item_count"] == 1

            success("Cart unchanged after rejection")

            # 10. Preview order.
            preview = await call(
                a,
                "preview_order",
            )

            confirmation_id = preview[
                "confirmation_id"
            ]

            assert preview["total"] <= 300

            assert preview["requires_confirmation"]

            success("Order preview generated")

            # 11. Reject missing approval.
            await call(
                a,
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "confirmed": False,
                },
                expect_error=True,
            )

            success("Order without approval rejected")

            # 12. Reject cross-user confirmation.
            await call(
                b,
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "confirmed": True,
                },
                expect_error=True,
            )

            success("Cross-user confirmation rejected")

            # 13. Simulate explicit user approval.
            placed = await call(
                a,
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "confirmed": True,
                },
            )

            order_id = placed["order_id"]

            assert placed["status"] == "PLACED"

            assert placed["total"] <= 300

            success("Approved simulated order placed")

            print("\n=== ORDER RESULT ===")

            print(
                json.dumps(
                    placed,
                    indent=2,
                )
            )

            # 14. Verify cart cleared.
            cart = await call(
                a,
                "view_cart",
            )

            assert cart["item_count"] == 0

            success("Cart cleared after checkout")

            # 15. Reject confirmation replay.
            await call(
                a,
                "place_order",
                {
                    "confirmation_id": confirmation_id,
                    "confirmed": True,
                },
                expect_error=True,
            )

            success("Confirmation replay rejected")

            # 16. Track order.
            tracked = await call(
                a,
                "track_order",
                {
                    "order_id": order_id,
                },
            )

            assert tracked["order_id"] == order_id

            assert tracked["status"] in {
                "PLACED",
                "ACCEPTED",
                "PREPARING",
                "OUT_FOR_DELIVERY",
                "DELIVERED",
            }

            success("Order tracking successful")

            print(
                "Current status:",
                tracked["status"],
            )

            # 17. Reject cross-user tracking.
            await call(
                b,
                "track_order",
                {
                    "order_id": order_id,
                },
                expect_error=True,
            )

            success("Cross-user tracking rejected")

            # 18. Reject cross-user cancellation.
            await call(
                b,
                "cancel_order",
                {
                    "order_id": order_id,
                },
                expect_error=True,
            )

            success("Cross-user cancellation rejected")


            # 19. Create a new order for cancellation.
            await call(
                a,
                "add_to_cart",
                {
                    "dish_id": dish_id,
                    "quantity": 1,
                },
            )

            cancel_preview = await call(
                a,
                "preview_order",
            )

            cancel_order = await call(
                a,
                "place_order",
                {
                    "confirmation_id": cancel_preview[
                    "confirmation_id"
                    ],
                    "confirmed": True,
                },
            )

            cancel_order_id = cancel_order["order_id"]

            cancelled = await call(
                a,
                "cancel_order",
                {
                    "order_id": cancel_order_id,
                },
            )

            assert cancelled["status"] == "CANCELLED"

            success("Owner successfully cancelled order")

            # 20. Verify cancellation is permanent.
            tracked_cancelled = await call(
                a,
                "track_order",
                {
                    "order_id": cancel_order_id,
                },
            )

            assert (
                tracked_cancelled["status"]
                == "CANCELLED"
            )

            success("Cancelled order remains cancelled")


    print("\n" + "=" * 60)

    print(
        f"SUCCESS: ALL {passed} "
        "MCP ORDERING TESTS PASSED"
    )

    print("=" * 60)


if __name__ == "__main__":

    asyncio.run(main())
