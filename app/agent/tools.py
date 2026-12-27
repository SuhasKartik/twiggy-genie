
import json
import os

from contextlib import asynccontextmanager

from copy import deepcopy

from mcp import ClientSession
from mcp.client.streamable_http import (
    streamablehttp_client,
)
from app.agent.events import emit_event

MCP_URL = os.getenv(
    "TWIGGY_MCP_URL",
    "http://127.0.0.1:8001/mcp",
)


# Mutating tools will be enabled after
# deterministic guardrails are implemented.
ALLOWED_TOOLS = frozenset({
    "search_restaurants",
    "get_menu",
    "view_cart",
    "track_order",
    "add_to_cart",
})


@asynccontextmanager
async def connect_mcp(token: str):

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



async def discover_tools(session):

    result = await session.list_tools()

    tools = []

    for tool in result.tools:

        if tool.name not in ALLOWED_TOOLS:
            continue

        parameters = deepcopy(
            tool.inputSchema
        )

        properties = parameters.get(
            "properties", {}
        )

        properties.pop(
            "constraints", None
        )

        if "required" in parameters:

            parameters["required"] = [
                field
                for field in parameters["required"]
                if field != "constraints"
            ]

        parameters["additionalProperties"] = False

        tools.append({
            "type": "function",
            "name": tool.name,
            "description": tool.description or "",
            "parameters": parameters,
            "strict": False,
        })

    return tools



async def execute_mcp_tool(
    session,
    name: str,
    arguments: dict,
):

    # Enforce the allowlist independently
    # of the language model.
    if name not in ALLOWED_TOOLS:

        return {
            "error": "Tool is not permitted"
        }

    
    await emit_event(
        "tool_start",
        {
            "name": name,
            "arguments": arguments,
        },
    )

    result = await session.call_tool(
        name,
        arguments=arguments,
    )

    await emit_event(
        "tool_end",
        {
            "name": name,
            "success": not result.isError,
        },
    )


    if result.isError:

        return {
            "error": "Tool execution failed",
            "details": [
                content.text
                for content in result.content
                if hasattr(content, "text")
            ],
        }

    structured = getattr(
        result,
        "structuredContent",
        None,
    )

    if structured is not None:
        return structured

    for content in result.content:

        if hasattr(content, "text"):

            try:
                return json.loads(content.text)

            except json.JSONDecodeError:
                return {"result": content.text}

    return {"error": "Empty tool response"}


async def execute_controlled_tool(
    session,
    name: str,
    arguments: dict,
):

    controlled_tools = {
        "preview_order",
        "place_order",
    }

    if name not in controlled_tools:

        return {
            "error": "Controlled tool not permitted"
        }

    result = await session.call_tool(
        name,
        arguments=arguments,
    )

    if result.isError:

        return {
            "error": "Tool execution failed",
            "details": [
                content.text
                for content in result.content
                if hasattr(content, "text")
            ],
        }

    structured = getattr(
        result,
        "structuredContent",
        None,
    )

    if structured is not None:

        return structured.get(
            "result",
            structured,
        )

    for content in result.content:

        if hasattr(content, "text"):

            try:

                return json.loads(content.text)

            except json.JSONDecodeError:

                return {
                    "error": "Invalid tool response"
                }

    return {
        "error": "Empty tool response"
    }

