
import asyncio

from uuid import UUID

import httpx

from app.agent.chat import chat_with_genie
from app.agent.tools import (
    connect_mcp,
    execute_mcp_tool,
)


BASE_URL = "http://127.0.0.1:8001"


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
                "budget": 500,
            },
        )

        response.raise_for_status()

        data = response.json()

        return (
            data.get("access_token")
            or data["token"]
        )


async def read_cart(token):

    async with connect_mcp(token) as session:

        result = await execute_mcp_tool(
            session,
            "view_cart",
            {},
        )

        assert "error" not in result, result

        return result.get("result", result)


async def main():

    print("=" * 60)
    print("TWIGGY GENIE - AI CART TEST")
    print("=" * 60)

    token = await create_user()

    conversation_id = None

    messages = [
        (
            "Find spicy vegetarian food under "
            "Rs 200, without peanuts, delivered "
            "within 30 minutes."
        ),
        "Add two Pani Puris to my cart.",
        "Add one more Pani Puri.",
        "Reduce the Pani Puri quantity to one.",
        "Remove Pani Puri from my cart.",
    ]

    expected_totals = [
        0,
        184,
        184,
        92,
        0,
    ]

    expected_quantities = [
        0,
        2,
        2,
        1,
        0,
    ]

    for index, message in enumerate(messages):

        print(f"\n=== TURN {index + 1} ===")
        print("USER:", message)

        result = await chat_with_genie(
            message=message,
            token=token,
            conversation_id=conversation_id,
        )

        conversation_id = UUID(
            result["conversation_id"]
        )

        print("\nGENIE:")
        print(result["reply"])

        print("\nTOOL CALLS:")

        for call in result["tool_calls"]:

            print(
                call["name"],
                call["arguments"],
            )

        # Independently verify the actual cart.
        cart = await read_cart(token)

        print("\nACTUAL CART TOTAL:")
        print(cart["total"])

        assert (
            float(cart["total"])
            == expected_totals[index]
        ), cart

        assert (
            sum(
                item["quantity"]
                for item in cart["items"]
            )
            == expected_quantities[index]
        ), cart

        for item in cart["items"]:

            assert item["dish_id"] == "D2707"
            assert item["veg_type"] == "veg"
            assert "peanut" not in item["allergens"]

        if index == 2:

            assert any(
                call["name"] == "add_to_cart"
                and "error" in call["result"]
                for call in result["tool_calls"]
            ), "Expected budget rejection"

        print(f"\nPASS: Turn {index + 1}")

    print("\n" + "=" * 60)

    print(
        "SUCCESS: ALL AI CART TESTS PASSED"
    )

    print("=" * 60)


if __name__ == "__main__":

    asyncio.run(main())
