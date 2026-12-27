
from app.models import Dish, User


DIET_ALLOWED_TYPES = {
    "veg": {"veg"},
    "jain": {"veg"},
    "eggetarian": {"veg", "egg"},
    "nonveg": {"veg", "egg", "nonveg"},
}


def check_diet(
    dish: Dish,
    diet: str,
) -> bool:

    allowed = DIET_ALLOWED_TYPES.get(diet, set())

    if dish.veg_type not in allowed:
        return False

    if diet == "jain" and not dish.jain_friendly:
        return False

    return True


def conflicting_allergens(
    dish: Dish,
    allergens: list[str],
) -> list[str]:

    return sorted(
        set(dish.allergens or [])
        & set(allergens)
    )


def check_dish_safety(
    dish: Dish,
    user: User,
    requested_diet: str | None = None,
    extra_allergens: list[str] | None = None,
) -> tuple[bool, list[str]]:

    reasons = []

    if not check_diet(dish, user.diet):
        reasons.append(
            f"Violates user diet: {user.diet}"
        )

    if requested_diet and not check_diet(
        dish, requested_diet
    ):
        reasons.append(
            f"Violates requested diet: {requested_diet}"
        )

    allergens = sorted(
        set(user.allergens or [])
        | set(extra_allergens or [])
    )

    conflicts = conflicting_allergens(
        dish,
        allergens,
    )

    if conflicts:
        reasons.append(
            "Contains restricted allergens: "
            + ", ".join(conflicts)
        )

    return len(reasons) == 0, reasons
