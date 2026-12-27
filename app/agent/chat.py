
from time import monotonic
from uuid import UUID

from app.agent.engine import run_agent

from app.agent.memory import (
    conversation_store,
)

from app.services.security import (
    decode_access_token,
)

from time import perf_counter

from app.agent.confirmation import (
    handle_confirmation,
)

from app.agent.constraints import (
    extract_constraints,
)

async def chat_with_genie(
    message: str,
    token: str,
    conversation_id: UUID | None = None,
):

    user_id = decode_access_token(token)

    message = message.strip()

    if not message:

        raise ValueError(
            "Message cannot be empty"
        )

    if len(message) > 4000:

        raise ValueError(
            "Message is too long"
        )

    if conversation_id is None:

        conversation = (
            conversation_store.create(
                user_id
            )
        )

    else:

        conversation = (
            conversation_store.get(
                user_id,
                conversation_id,
            )
        )

    async with conversation.lock:

        conversation.constraints = (
            extract_constraints(
                message,
                conversation.constraints,
            )
        )


        start = perf_counter()

        controlled = await handle_confirmation(
            conversation,
            message,
            token,
        )

        if controlled is not None:

            conversation.history.extend([
                {
                    "role": "user",
                    "content": message,
                },
                {
                    "role": "assistant",
                    "content": controlled["reply"],
                },
            ])

            conversation.last_activity = monotonic()

            return {
                "conversation_id": str(
                    conversation.id
                ),
                "reply": controlled["reply"],
                "tool_calls": controlled["tool_calls"],
                "constraints": dict(
                    conversation.constraints
                ),
                "metrics": {
                    "model": "deterministic-controller",
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "total_tokens": 0,
                    "tool_call_count": len(
                        controlled["tool_calls"]
                    ),
                    "latency_seconds": round(
                        perf_counter() - start,
                        3,
                    ),
                },
            }


        result = await run_agent(
            message=message,
            token=token,
            history=conversation.history,
            constraints=conversation.constraints,
        )

        conversation.history = result["history"]

        conversation.last_activity = monotonic()

        return {
            "conversation_id": str(
                conversation.id
            ),
            "reply": result["reply"],
            "tool_calls": result["tool_calls"],
            "metrics": result["metrics"],
            "constraints": dict(
                conversation.constraints
            ),
        }
