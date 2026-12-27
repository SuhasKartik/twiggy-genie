
import asyncio
from uuid import UUID

import httpx

from app.agent.chat import chat_with_genie
from app.agent.tools import (
    connect_mcp,
    execute_mcp_tool,
)

BASE_URL = "http://127.0.0.1:8001"


async def main():

    print("=" * 60)
    print("TWIGGY GENIE - CHECKOUT TEST")
    print("=" * 60)

    async with httpx.AsyncClient(timeout=30) as client:

        response = await client.post(
            f"{BASE_URL}/api/eval/token",
            json={
                "city": "Bengaluru",
                "diet": "veg",
                "allergens": ["peanut"],
                "budget": 500,
            },
        )

        response.raise_for_status()

        data = response.json()

        token = (
            data.get("access_token")
            or data["token"]
        )

    conversation_id = None

    async def send(message):

        nonlocal conversation_id

        result = await chat_with_genie(
            message=message,
            token=token,
            conversation_id=conversation_id,
        )

        conversation_id = UUID(
            result["conversation_id"]
        )

        print("\nUSER:", message)
        print("\nGENIE:", result["reply"])

        print("\nTOOLS:", [
            call["name"]
            for call in result["tool_calls"]
        ])

        return result

    async def read_cart():

        async with connect_mcp(token) as session:

            result = await execute_mcp_tool(
                session,
                "view_cart",
                {},
            )

            assert "error" not in result, result

            return result.get("result", result)

    # TEST 1: Search

    await send(
        "Find spicy vegetarian food under "
        "Rs 200 without peanuts, delivered "
        "within 30 minutes."
    )

    print("\nPASS 01: Food search completed")

    # TEST 2: Add dish

    await send(
        "Add two Pani Puris to my cart."
    )

    cart = await read_cart()

    assert float(cart["total"]) == 184, cart

    print("\nPASS 02: Cart total verified")

    # TEST 3: Generate preview

    preview = await send("Checkout")

    assert any(
        call["name"] == "preview_order"
        and "error" not in call["result"]
        for call in preview["tool_calls"]
    ), preview

    assert not any(
        call["name"] == "place_order"
        for call in preview["tool_calls"]
    )

    print("\nPASS 03: Order preview generated")

    # TEST 4: Checkout must not clear cart

    cart = await read_cart()

    assert float(cart["total"]) == 184, cart

    print("\nPASS 04: Cart preserved before approval")

    # TEST 5: Explicit approval

    approved = await send("Yes, confirm")

    placed = next(
        (
            call["result"]
            for call in approved["tool_calls"]
            if call["name"] == "place_order"
        ),
        None,
    )

    assert placed is not None, approved
    assert "error" not in placed, placed
    assert placed["status"] == "PLACED", placed
    assert float(placed["total"]) == 184, placed

    order_id = placed["order_id"]

    print("\nPASS 05: Approved order placed")
    print("ORDER ID:", order_id)

    # TEST 6: Cart cleared

    cart = await read_cart()

    assert float(cart["total"]) == 0, cart

    print("\nPASS 06: Cart cleared after checkout")

    # TEST 7: Repeated approval cannot place order

    repeated = await send("Yes, confirm")

    assert not any(
        call["name"] == "place_order"
        for call in repeated["tool_calls"]
    )

    print("\nPASS 07: Repeated approval blocked")

    # TEST 8: Track actual order

    async with connect_mcp(token) as session:

        tracked = await execute_mcp_tool(
            session,
            "track_order",
            {"order_id": order_id},
        )

        assert "error" not in tracked, tracked

        tracked = tracked.get("result", tracked)

        assert tracked["order_id"] == order_id

        print("ORDER STATUS:", tracked["status"])

    print("\nPASS 08: Order tracking verified")

    print("\n" + "=" * 60)
    print("SUCCESS: ALL 8 CHECKOUT TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":

    asyncio.run(main())
