
import asyncio

import httpx

from mcp import ClientSession
from mcp.client.streamable_http import (
    streamablehttp_client,
)


BASE_URL = "http://127.0.0.1:8001"
MCP_URL = f"{BASE_URL}/mcp"


EXPECTED_TOOLS = {
    "search_restaurants",
    "get_menu",
    "add_to_cart",
    "view_cart",
    "preview_order",
    "place_order",
    "track_order",
    "cancel_order",
}


async def main():

    print("=" * 60)
    print("TWIGGY GENIE - MCP INTEGRATION TEST")
    print("=" * 60)

    async with httpx.AsyncClient(
        timeout=30
    ) as client:

        # Test 1: Missing token.
        response = await client.get(MCP_URL)

        assert response.status_code == 401

        print("\nPASS: Missing token rejected")

        # Test 2: Invalid token.
        response = await client.get(
            MCP_URL,
            headers={
                "Authorization": "Bearer invalid-token"
            },
        )

        assert response.status_code == 401

        print("PASS: Invalid token rejected")

        # Test 3: Create evaluation user.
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
            or data.get("token")
        )

        assert token

        print("PASS: Evaluation token generated")

    headers = {
        "Authorization": f"Bearer {token}"
    }

    # Connect using the official MCP client.
    async with streamablehttp_client(
        MCP_URL,
        headers=headers,
    ) as (read, write, _):

        async with ClientSession(
            read,
            write,
        ) as session:

            # Test 4: Initialize MCP session.
            result = await session.initialize()

            print("\nPASS: MCP session initialized")

            print(
                "Server:",
                result.serverInfo.name,
            )

            print(
                "Protocol:",
                result.protocolVersion,
            )

            # Test 5: Discover tools.
            result = await session.list_tools()

            discovered = {
                tool.name
                for tool in result.tools
            }

            print("\n=== DISCOVERED TOOLS ===")

            for tool in result.tools:
                print(f"  - {tool.name}")

            missing = EXPECTED_TOOLS - discovered

            assert not missing, (
                f"Missing tools: {missing}"
            )

            print(
                "\nPASS: All 8 mandatory tools discovered"
            )

            # Test 6: View authenticated user's cart.
            result = await session.call_tool(
                "view_cart",
                arguments={},
            )

            assert not result.isError, result.content

            print("\n=== VIEW CART RESULT ===")

            for content in result.content:

                if hasattr(content, "text"):
                    print(content.text)

            print("\nPASS: Authenticated tool execution")

    print("\n" + "=" * 60)
    print("SUCCESS: ALL 6 MCP INTEGRATION TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":

    asyncio.run(main())
