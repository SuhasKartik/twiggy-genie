
from openai import AsyncOpenAI

from app.config import settings


def get_openai_client():

    api_key = settings.OPENAI_API_KEY

    if hasattr(api_key, "get_secret_value"):
        api_key = api_key.get_secret_value()

    if not api_key:
        raise RuntimeError(
            "OpenAI API key is not configured"
        )

    return AsyncOpenAI(
        api_key=api_key,
        timeout=60,
        max_retries=2,
    )
