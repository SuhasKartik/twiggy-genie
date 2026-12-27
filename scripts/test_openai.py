
from importlib.metadata import version
from time import perf_counter

from openai import OpenAI
from openai import AuthenticationError
from openai import RateLimitError
from openai import APIConnectionError
from openai import NotFoundError

from app.config import settings


def main():

    print("=" * 60)
    print("TWIGGY GENIE - OPENAI CONNECTION TEST")
    print("=" * 60)

    print("OpenAI SDK:", version("openai"))
    print("Configured model:", settings.OPENAI_MODEL)

    api_key = settings.OPENAI_API_KEY

    if hasattr(api_key, "get_secret_value"):
        api_key = api_key.get_secret_value()

    if not api_key:
        raise ValueError("OPENAI_API_KEY is missing")

    print("PASS: API key configured")

    client = OpenAI(
        api_key=api_key,
        timeout=30,
        max_retries=0,
    )

    try:

        start = perf_counter()

        response = client.responses.create(
            model=settings.OPENAI_MODEL,
            input=(
                "Reply with exactly this sentence: "
                "Twiggy Genie is ready!"
            ),
            max_output_tokens=100,
            store=False,
        )

        latency = perf_counter() - start

        print("\n=== MODEL RESPONSE ===")
        print(response.output_text)

        print("\n=== PERFORMANCE ===")
        print("Model:", response.model)
        print(f"Latency: {latency:.2f} seconds")

        if response.usage:

            print(
                "Input tokens:",
                response.usage.input_tokens,
            )

            print(
                "Output tokens:",
                response.usage.output_tokens,
            )

            print(
                "Total tokens:",
                response.usage.total_tokens,
            )

        assert response.output_text.strip()

        print("\nPASS: OpenAI API connection")
        print("PASS: Model response generated")

        print("\n" + "=" * 60)
        print("SUCCESS: OPENAI CONNECTION VERIFIED")
        print("=" * 60)

    except AuthenticationError:

        print("ERROR: Invalid OpenAI API key")
        raise SystemExit(1)

    except RateLimitError:

        print("ERROR: API quota or rate limit exceeded")
        raise SystemExit(1)

    except APIConnectionError:

        print("ERROR: Could not connect to OpenAI")
        raise SystemExit(1)

    except NotFoundError:

        print("ERROR: Configured model unavailable")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
