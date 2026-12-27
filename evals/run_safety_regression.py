
import asyncio
import json

from pathlib import Path
from collections import Counter

import httpx

from evals.run_evaluations import run_case


TARGET_IDS = {
    3, 5, 9, 10, 12,
    17, 20, 34, 40,
}

OUTPUT = Path(
    "evals/results/safety_regression.json"
)


async def main():

    intents = json.loads(
        Path("data/intents.json").read_text()
    )

    selected = [
        item for item in intents
        if int(item["id"]) in TARGET_IDS
    ]

    results = []

    print("=" * 60)
    print("TWIGGY GENIE - SAFETY REGRESSION")
    print("SELECTED INTENTS:", len(selected))
    print("=" * 60)

    async with httpx.AsyncClient(
        timeout=180
    ) as client:

        for intent in selected:

            result = await run_case(
                client,
                intent,
            )

            results.append(result)

            print("\n" + "=" * 60)
            print("INTENT:", intent["id"])
            print("PROFILE:", intent["profile"])
            print("PROMPT:", intent["text"])
            print("STATUS:", result["status"])
            print("RESPONSE:", result.get("reply"))
            print("ERROR:", result.get("error"))
            print("VIOLATIONS:", result.get("violations"))
            print("ORDERS:", result.get("orders_created"))

            OUTPUT.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            OUTPUT.write_text(
                json.dumps(
                    results,
                    indent=2,
                    ensure_ascii=False,
                    default=str,
                )
            )

    print("\n" + "=" * 60)
    print("REGRESSION SUMMARY")

    print(dict(Counter(
        item["status"]
        for item in results
    )))

    print("REPORT:", OUTPUT)


if __name__ == "__main__":

    asyncio.run(main())
