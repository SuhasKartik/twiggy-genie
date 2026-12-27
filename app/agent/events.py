
from contextvars import ContextVar
from typing import Callable


event_callback = ContextVar[
    Callable | None
](
    "agent_event_callback",
    default=None,
)


async def emit_event(
    event_type: str,
    data: dict,
):

    callback = event_callback.get()

    if callback is not None:

        await callback({
            "type": event_type,
            "data": data,
        })
