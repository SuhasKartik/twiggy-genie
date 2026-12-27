
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials,
)

from pydantic import BaseModel, Field

from app.agent.chat import chat_with_genie
from app.services.auth import get_current_user

import asyncio
import json
import logging

from fastapi.responses import StreamingResponse

from app.agent.events import event_callback


router = APIRouter(
    prefix="/api/chat",
    tags=["Genie Chat"],
)

bearer = HTTPBearer(auto_error=False)


class ChatRequest(BaseModel):

    message: str = Field(
        min_length=1,
        max_length=4000,
    )

    conversation_id: UUID | None = None


@router.post("")
async def chat(
    request: ChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(
        bearer
    ),
    user=Depends(get_current_user),
):

    if credentials is None:

        raise HTTPException(
            status_code=401,
            detail="Authentication required",
        )

    try:

        return await chat_with_genie(
            message=request.message,
            token=credentials.credentials,
            conversation_id=request.conversation_id,
        )

    except ValueError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail=(
                "Genie could not complete your "
                "request. Please check your cart "
                "or orders before retrying."
            ),
        )


@router.post("/stream")
async def stream_chat(
    request: ChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(
        bearer
    ),
    user=Depends(get_current_user),
):

    if credentials is None:

        raise HTTPException(
            status_code=401,
            detail="Authentication required",
        )

    async def generate():

        queue = asyncio.Queue()

        async def publish(event):

            await queue.put(event)

        async def worker():

            context_token = event_callback.set(
                publish
            )

            try:

                await publish({
                    "type": "status",
                    "data": {
                        "message": "Genie is thinking..."
                    },
                })

                result = await chat_with_genie(
                    message=request.message,
                    token=credentials.credentials,
                    conversation_id=request.conversation_id,
                )

                await publish({
                    "type": "done",
                    "data": result,
                })

            except Exception:

                logging.getLogger(__name__).exception(
                    "Genie streaming request failed"
                )

                await publish({
                    "type": "error",
                    "data": {
                        "message": (
                            "Unable to complete request. "
                            "Check your cart or orders "
                            "before retrying."
                        )
                    },
                })

            finally:

                event_callback.reset(
                    context_token
                )

                await queue.put(None)

        task = asyncio.create_task(worker())

        try:

            while True:

                try:

                    event = await asyncio.wait_for(
                        queue.get(),
                        timeout=15,
                    )

                except asyncio.TimeoutError:

                    yield ": keep-alive\n\n"

                    continue

                if event is None:
                    break

                yield (
                    "data: "
                    + json.dumps(
                        event,
                        default=str,
                    )
                    + "\n\n"
                )

        finally:

            if not task.done():

                task.cancel()

            await asyncio.gather(
                task,
                return_exceptions=True,
            )

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
