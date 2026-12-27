
import re

from decimal import Decimal


DIET_TYPES = {
    "jain": {"veg"},
    "veg": {"veg"},
    "eggetarian": {"veg", "egg"},
    "nonveg": {"veg", "egg", "nonveg"},
}


ALLERGEN_PATTERNS = {
    "peanut": r"peanuts?",
    "tree_nut": r"tree[\s_-]*nuts?",
    "dairy": r"dairy|milk",
    "egg": r"eggs?",
    "gluten": r"gluten",
    "soy": r"soy|soya",
    "shellfish": r"shellfish",
}


def extract_constraints(
    message: str,
    previous: dict | None = None,
) -> dict:

    constraints = dict(previous or {})

    text = message.lower().strip()

    # Extract explicit budget restrictions.
    budget_match = re.search(
        r"(?:under|below|within|up to|at most|"
        r"maximum|max|budget(?:\s+of|\s+is)?)"
        r"\s*(?:₹|rs\.?|inr)?\s*"
        r"(\d+(?:\.\d{1,2})?)"
        r"(?![\d.])"
        r"(?!\s*(?:minutes?|mins?|hours?|hrs?))",
        text,
    )

    if budget_match:

        amount = Decimal(
            budget_match.group(1)
        )

        if amount > 0:

            old_budget = constraints.get(
                "max_price"
            )

            constraints["max_price"] = (
                min(float(amount), old_budget)
                if old_budget is not None
                else float(amount)
            )

    # Extract maximum delivery time.
    eta_match = re.search(
        r"(?:within|under|below|at most|"
        r"maximum|max)\s*"
        r"(\d+)\s*(?:minutes?|mins?)\b",
        text,
    )

    if eta_match:

        eta = int(eta_match.group(1))

        if eta > 0:

            old_eta = constraints.get(
                "max_eta"
            )

            constraints["max_eta"] = (
                min(eta, old_eta)
                if old_eta is not None
                else eta
            )

    # Extract explicit dietary restrictions.
    requested_diet = None

    if re.search(r"\bjain\b", text):

        requested_diet = "jain"

    elif re.search(
        r"\beggetarian\b",
        text,
    ):

        requested_diet = "eggetarian"

    elif re.search(
        r"\b(?:vegetarian|veg)\b",
        text,
    ) and not re.search(
        r"\bnon[\s-]?veg(?:etarian)?\b",
        text,
    ):

        requested_diet = "veg"

    if requested_diet:

        priority = {
            "nonveg": 0,
            "eggetarian": 1,
            "veg": 2,
            "jain": 3,
        }

        existing = constraints.get(
            "diet",
            "nonveg",
        )

        if (
            priority[requested_diet]
            >= priority[existing]
        ):

            constraints["diet"] = (
                requested_diet
            )

    # Allergen restrictions accumulate.
    allergens = set(
        constraints.get("allergens", [])
    )

    for allergen, pattern in (
        ALLERGEN_PATTERNS.items()
    ):

        exclusion = (
            rf"\b(?:no|without|avoid|"
            rf"allergic to)\s+"
            rf"(?:any\s+)?(?:{pattern})\b"
        )

        free_from = (
            rf"\b(?:{pattern})[\s-]*free\b"
        )

        if (
            re.search(exclusion, text)
            or re.search(free_from, text)
        ):

            allergens.add(allergen)

    constraints["allergens"] = sorted(
        allergens
    )

    return constraints


def enforce_search_constraints(
    arguments: dict,
    constraints: dict,
) -> dict:

    result = dict(arguments)

    priority = {
        "nonveg": 0,
        "eggetarian": 1,
        "veg": 2,
        "jain": 3,
    }

    saved_diet = constraints.get("diet")

    requested_diet = result.get("diet")

    if saved_diet:

        if (
            priority.get(saved_diet, 0)
            > priority.get(requested_diet, 0)
        ):

            result["diet"] = saved_diet

    allergens = set(
        result.get("allergens") or []
    )

    allergens.update(
        constraints.get("allergens", [])
    )

    result["allergens"] = sorted(
        allergens
    )

    for field in ["max_price", "max_eta"]:

        restriction = constraints.get(field)

        if restriction is None:
            continue

        current = result.get(field)

        result[field] = (
            min(current, restriction)
            if current is not None
            else restriction
        )

    return result
