
import asyncio
import json

from uuid import UUID

import httpx

from app.agent.chat import (
    chat_with_genie,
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
                "budget": 300,
            },
        )

        response.raise_for_status()

        data = response.json()

        return (
            data.get("access_token")
            or data["token"]
        )


async def main():

    print("=" * 60)
    print("TWIGGY GENIE - MEMORY TEST")
    print("=" * 60)

    token = await create_user()

    messages = [
        (
            "Find me something spicy and vegetarian "
            "under Rs 300, without peanuts, "
            "delivered within 30 minutes."
        ),
        "Which of those is the cheapest?",
        "What was my original budget and allergy restriction?",
    ]

    conversation_id = None

    for index, message in enumerate(
        messages,
        start=1,
    ):

        print(f"\n=== TURN {index} ===")

        print("USER:", message)

        result = await chat_with_genie(
            message=message,
            token=token,
            conversation_id=conversation_id,
        )

        returned_id = UUID(
            result["conversation_id"]
        )

        if conversation_id is not None:

            assert returned_id == conversation_id

        conversation_id = returned_id

        print("\nGENIE:")

        print(result["reply"])

        print("\nMETRICS:")

        print(
            json.dumps(
                result["metrics"],
                indent=2,
            )
        )

        assert result["reply"].strip()

        if index == 2:

            assert "pani puri" in (
                result["reply"].lower()
            )

            assert "92" in result["reply"]

        if index == 3:

            assert "300" in result["reply"]

            assert "peanut" in (
                result["reply"].lower()
            )

        print(f"\nPASS: Turn {index}")

    # Verify conversation ownership.
    other_token = await create_user()

    try:

        await chat_with_genie(
            message="Show me the previous conversation",
            token=other_token,
            conversation_id=conversation_id,
        )

    except ValueError:

        print(
            "\nPASS: Cross-user conversation "
            "access rejected"
        )

    else:

        raise AssertionError(
            "Conversation isolation failed"
        )

    print("\n" + "=" * 60)
    print(
        "SUCCESS: CONVERSATION MEMORY TEST PASSED"
    )

    print("=" * 60)


if __name__ == "__main__":

    asyncio.run(main())
