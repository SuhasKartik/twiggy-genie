
import time
from collections import deque

from starlette.responses import JSONResponse


class RateLimitMiddleware:

    def __init__(self, app):
        self.app = app

        self.rules = {
            "/api/chat": (6, 60),
            "/api/chat/stream": (6, 60),
            "/api/eval/token": (10, 60),
            "/api/auth/signup": (5, 60),
            "/api/auth/login": (10, 60),
        }

        self.requests = {}
        self.chat_requests = deque()

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "").rstrip("/")

        if (
            scope.get("method") != "POST"
            or path not in self.rules
        ):
            await self.app(scope, receive, send)
            return

        now = time.monotonic()
        limit, window = self.rules[path]

        is_chat = path in {
            "/api/chat",
            "/api/chat/stream",
        }

        client = scope.get("client")
        ip = client[0] if client else "unknown"

        group = "/api/chat" if is_chat else path
        key = (ip, group)

        for old_key, timestamps in list(
            self.requests.items()
        ):
            while timestamps and now - timestamps[0] >= 60:
                timestamps.popleft()

            if not timestamps:
                del self.requests[old_key]

        timestamps = self.requests.setdefault(
            key, deque()
        )

        while timestamps and now - timestamps[0] >= window:
            timestamps.popleft()

        while (
            self.chat_requests
            and now - self.chat_requests[0] >= 3600
        ):
            self.chat_requests.popleft()

        if (
            len(timestamps) >= limit
            or (
                is_chat
                and len(self.chat_requests) >= 60
            )
        ):
            response = JSONResponse(
                status_code=429,
                content={
                    "detail": (
                        "Demo usage limit reached. "
                        "Please try again later."
                    )
                },
                headers={"Retry-After": "60"},
            )

            await response(scope, receive, send)
            return

        timestamps.append(now)

        if is_chat:
            self.chat_requests.append(now)

        await self.app(scope, receive, send)
