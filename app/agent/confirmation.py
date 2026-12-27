
from datetime import datetime, timezone

from app.agent.tools import (
    connect_mcp,
    execute_controlled_tool,
)


PREVIEW_COMMANDS = {
    "checkout",
    "check out",
    "preview order",
    "preview my order",
    "place order",
    "place my order",
    "proceed to checkout",
    "proceed with the order",
    "order now",
}


APPROVAL_COMMANDS = {
    "yes",
    "confirm",
    "yes confirm",
    "yes, confirm",
    "confirm order",
    "yes, place the order",
    "yes place the order",
}


EXTRA_APPROVAL_COMMANDS = {
    "confirm high value order",
    "yes, confirm high value order",
}


def normalize_message(message: str):

    return " ".join(
        message.lower().strip().split()
    ).rstrip(".!")


def format_preview(preview: dict):

    lines = [
        "Please review your simulated order:",
        "",
    ]

    for item in preview["items"]:

        lines.append(
            f"- {item['name']} x "
            f"{item['quantity']} "
            f"- Rs {item['line_total']:.2f}"
        )

    lines.extend([
        "",
        f"Subtotal: Rs {preview['subtotal']:.2f}",
        f"Delivery fee: Rs {preview['delivery_fee']:.2f}",
        f"Total: Rs {preview['total']:.2f}",
        f"Estimated delivery: "
        f"{preview['eta_minutes']} minutes",
        f"Address: {preview['address']}",
        "",
        "This is a simulated order.",
        "Reply 'Yes, confirm' to approve.",
        "Confirmation expires in 5 minutes.",
    ])

    return "\n".join(lines)


async def handle_confirmation(
    conversation,
    message: str,
    token: str,
):

    text = normalize_message(message)

    pending = conversation.pending_confirmation

    if text in PREVIEW_COMMANDS:

        conversation.pending_confirmation = None

        arguments = {
            "constraints": dict(
                conversation.constraints
            )
        }

        async with connect_mcp(token) as session:

            result = await execute_controlled_tool(
                session,
                "preview_order",
                arguments,
            )

        calls = [{
            "name": "preview_order",
            "arguments": arguments,
            "result": result,
        }]

        if "error" in result:

            return {
                "reply": (
                    "Unable to preview your order. "
                    + "; ".join(
                        result.get("details", [])
                    )
                ),
                "tool_calls": calls,
            }

        conversation.pending_confirmation = {
            "preview": result,
            "constraints": dict(
                conversation.constraints
            ),
            "first_approval": False,
        }

        return {
            "reply": format_preview(result),
            "tool_calls": calls,
        }

    if pending is None:

        if text in EXTRA_APPROVAL_COMMANDS:

            return {
                "reply": (
                    "No order is awaiting approval. "
                    "Request checkout first."
                ),
                "tool_calls": [],
            }

        return None

    if (
        text not in APPROVAL_COMMANDS
        and text not in EXTRA_APPROVAL_COMMANDS
    ):

        # Any other message invalidates approval.
        conversation.pending_confirmation = None

        return None

    preview = pending["preview"]

    expires_at = datetime.fromisoformat(
        preview["expires_at"]
    )

    if expires_at <= datetime.now(timezone.utc):

        conversation.pending_confirmation = None

        return {
            "reply": (
                "Your confirmation expired. "
                "Please request checkout again."
            ),
            "tool_calls": [],
        }

    if (
        pending["constraints"]
        != conversation.constraints
    ):

        conversation.pending_confirmation = None

        return {
            "reply": (
                "Your restrictions have changed. "
                "Please request a new order preview."
            ),
            "tool_calls": [],
        }

    requires_extra = preview[
        "requires_extra_confirmation"
    ]

    if requires_extra:

        if not pending["first_approval"]:

            if text not in APPROVAL_COMMANDS:

                return {
                    "reply": (
                        "Please approve the order "
                        "preview first."
                    ),
                    "tool_calls": [],
                }

            pending["first_approval"] = True

            return {
                "reply": (
                    f"Your order total is "
                    f"Rs {preview['total']:.2f}, "
                    "which exceeds Rs 2000. "
                    "For additional approval, reply "
                    "'Confirm high value order'."
                ),
                "tool_calls": [],
            }

        if text not in EXTRA_APPROVAL_COMMANDS:

            return {
                "reply": (
                    "Please reply "
                    "'Confirm high value order' "
                    "to provide additional approval."
                ),
                "tool_calls": [],
            }

    elif text not in APPROVAL_COMMANDS:

        return {
            "reply": (
                "Please reply 'Yes, confirm' "
                "to approve your order."
            ),
            "tool_calls": [],
        }

    arguments = {
        "confirmation_id": preview[
            "confirmation_id"
        ],
        "confirmed": True,
        "extra_confirmed": requires_extra,
        "constraints": dict(
            conversation.constraints
        ),
    }

    # Consume pending approval before execution.
    conversation.pending_confirmation = None

    async with connect_mcp(token) as session:

        result = await execute_controlled_tool(
            session,
            "place_order",
            arguments,
        )

    calls = [{
        "name": "place_order",
        "arguments": arguments,
        "result": result,
    }]

    if "error" in result:

        return {
            "reply": (
                "Order placement was rejected. "
                + "; ".join(
                    result.get("details", [])
                )
                + " Please request checkout again."
            ),
            "tool_calls": calls,
        }

    return {
        "reply": (
            "Your simulated order has been "
            "placed successfully!\n\n"
            f"Order ID: {result['order_id']}\n"
            f"Status: {result['status']}\n"
            f"Total: Rs {result['total']:.2f}\n"
            f"Estimated delivery: "
            f"{result['eta_minutes']} minutes"
        ),
        "tool_calls": calls,
    }
