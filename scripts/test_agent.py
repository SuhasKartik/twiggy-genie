
import asyncio
import json

import httpx

from app.agent.engine import run_agent


BASE_URL = "http://127.0.0.1:8001"


async def main():

    print("=" * 60)
    print("TWIGGY GENIE - FIRST AI AGENT TEST")
    print("=" * 60)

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

        token = (
            data.get("access_token")
            or data["token"]
        )

    print("\nPASS: Evaluation user created")

    message = (
        "Find me something spicy and vegetarian "
        "under Rs 300, without peanuts, "
        "delivered within 30 minutes."
    )

    print("\nUSER:")
    print(message)

    result = await run_agent(
        message=message,
        token=token,
    )

    print("\n=== TOOL CALLS ===")

    for call in result["tool_calls"]:

        print("\nTool:", call["name"])

        print(
            json.dumps(
                call["arguments"],
                indent=2,
            )
        )

    print("\n=== GENIE RESPONSE ===")
    print(result["reply"])

    print("\n=== PERFORMANCE METRICS ===")

    print(
        json.dumps(
            result["metrics"],
            indent=2,
        )
    )

    assert result["reply"].strip()

    search_calls = [
        call
        for call in result["tool_calls"]
        if call["name"] == "search_restaurants"
        and "error" not in call["result"]
    ]

    assert search_calls, (
        "Agent did not successfully search restaurants"
    )

    verified = []

    for call in search_calls:

        for restaurant in call["result"].get(
            "restaurants", []
        ):

            for dish in restaurant.get(
                "recommended_dishes", []
            ):

                assert dish["veg_type"] == "veg"
                assert "peanut" not in dish["allergens"]
                assert dish["price"] <= 300
                assert dish["eta_minutes"] <= 30
                assert dish["spice_level"] >= 3

                verified.append(dish)

    assert verified, "No suitable dishes returned"

    print("\nPASS: Agent invoked MCP search tool")
    print("PASS: Returned dishes satisfy constraints")
    print("PASS: Natural-language response generated")

    print("\n" + "=" * 60)
    print("SUCCESS: FIRST AI AGENT TEST PASSED")
    print("=" * 60)


if __name__ == "__main__":

    asyncio.run(main())
