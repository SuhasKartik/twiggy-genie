
from starlette.concurrency import run_in_threadpool

from app.database import SessionLocal
from app.models import User

from app.mcp_server.auth import (
    current_mcp_user_id,
)

from app.services.cart import CartError
from app.services.order import OrderError


async def execute_tool(action, *args, **kwargs):

    user_id = current_mcp_user_id.get()

    if user_id is None:

        raise ValueError(
            "Authentication required"
        )

    def run():

        with SessionLocal() as db:

            user = db.get(User, user_id)

            if user is None or not user.is_active:

                raise ValueError(
                    "Invalid or inactive user"
                )

            try:

                return action(
                    db,
                    user,
                    *args,
                    **kwargs,
                )

            except (CartError, OrderError) as exc:

                db.rollback()

                raise ValueError(str(exc)) from exc

            except Exception:

                db.rollback()
                raise

    return await run_in_threadpool(run)
