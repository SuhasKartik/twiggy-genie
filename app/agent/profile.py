
import asyncio

from app.database import SessionLocal
from app.models.user import User
from app.services.security import decode_access_token


def load_user_profile(token: str) -> dict:

    user_id = decode_access_token(token)

    with SessionLocal() as db:

        user = db.get(User, user_id)

        if user is None or not user.is_active:

            raise ValueError(
                "Invalid or inactive user"
            )

        return {
            "city": user.city,
            "diet": user.diet,
            "allergens": list(user.allergens or []),
            "budget": float(user.budget),
            "currency": "INR",
        }


async def get_agent_profile(token: str) -> dict:

    return await asyncio.to_thread(
        load_user_profile,
        token,
    )
