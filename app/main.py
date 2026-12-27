
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from app.guardrails.rate_limit import RateLimitMiddleware
from fastapi.staticfiles import StaticFiles

from app.routes.auth import router as auth_router
from app.routes.eval import router as eval_router
from app.routes.catalogue import router as catalogue_router
from app.routes.cart import router as cart_router
from app.routes.order import router as order_router
from app.routes.chat import router as chat_router
from app.routes.web import router as web_router

from app.mcp_server.server import mcp
from app.mcp_server.auth import MCPAuthMiddleware


BASE_DIR = Path(__file__).resolve().parents[1]

mcp_app = mcp.streamable_http_app()


@asynccontextmanager
async def lifespan(app: FastAPI):

    async with mcp.session_manager.run():

        yield


app = FastAPI(
    title="Twiggy Genie",
    description="AI-powered food ordering over MCP",
    version="1.0.0",
    lifespan=lifespan,
)


app.add_middleware(RateLimitMiddleware)

app.include_router(auth_router)
app.include_router(eval_router)
app.include_router(catalogue_router)
app.include_router(cart_router)
app.include_router(order_router)
app.include_router(chat_router)
app.include_router(web_router)


@app.get("/api/health")
def health_check():

    return {
        "status": "healthy",
        "service": "twiggy-commerce",
        "version": "1.0.0",
    }


app.mount(
    "/static",
    StaticFiles(
        directory=BASE_DIR / "static"
    ),
    name="static",
)


# MCP catch-all mount must remain last.

app.mount(
    "/",
    MCPAuthMiddleware(mcp_app),
)
