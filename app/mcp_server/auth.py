
from contextvars import ContextVar
from uuid import UUID

from starlette.responses import JSONResponse

from app.database import SessionLocal
from app.models import User
from app.services.security import decode_access_token


current_mcp_user_id: ContextVar[UUID | None] = (
    ContextVar(
        "current_mcp_user_id",
        default=None,
    )
)


class MCPAuthMiddleware:

    def __init__(self, app):
        self.app = app

    async def __call__(
        self,
        scope,
        receive,
        send,
    ):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = dict(scope.get("headers", []))

        authorization = headers.get(
            b"authorization", b""
        ).decode("latin-1")

        scheme, _, token = authorization.partition(" ")

        if scheme.lower() != "bearer" or not token.strip():

            response = JSONResponse(
                {"detail": "Bearer token required"},
                status_code=401,
                headers={
                    "WWW-Authenticate": "Bearer"
                },
            )

            await response(scope, receive, send)
            return

        try:
            user_id = decode_access_token(
                token.strip()
            )

        except ValueError:

            response = JSONResponse(
                {"detail": "Invalid or expired token"},
                status_code=401,
                headers={
                    "WWW-Authenticate": "Bearer"
                },
            )

            await response(scope, receive, send)
            return

        from starlette.concurrency import run_in_threadpool

        def validate_user():

            with SessionLocal() as db:

                user = db.get(User, user_id)

                return (
                    user is not None
                    and user.is_active
                )

        active = await run_in_threadpool(
            validate_user
        )

        if not active:

            response = JSONResponse(
                {"detail": "Invalid or inactive user"},
                status_code=401,
                headers={
                    "WWW-Authenticate": "Bearer"
                },
            )

            await response(scope, receive, send)
            return

        context_token = current_mcp_user_id.set(
            user_id
        )

        try:

            await self.app(scope, receive, send)

        finally:

            current_mcp_user_id.reset(
                context_token
            )
