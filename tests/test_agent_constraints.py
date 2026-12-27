
from app.agent.constraints import (
    extract_constraints,
    enforce_search_constraints,
)


def test_extract_budget():

    result = extract_constraints(
        "Find food under Rs 200"
    )

    assert result["max_price"] == 200


def test_extract_diet():

    result = extract_constraints(
        "I want vegetarian food"
    )

    assert result["diet"] == "veg"


def test_extract_jain():

    result = extract_constraints(
        "Find Jain food"
    )

    assert result["diet"] == "jain"


def test_extract_allergen():

    result = extract_constraints(
        "Something without peanuts"
    )

    assert "peanut" in result["allergens"]


def test_extract_eta():

    result = extract_constraints(
        "Delivered within 30 minutes"
    )

    assert result["max_eta"] == 30

    assert "max_price" not in result


def test_combined_constraints():

    result = extract_constraints(
        "Vegetarian food under Rs 300, "
        "without peanuts, delivered "
        "within 30 minutes"
    )

    assert result["diet"] == "veg"
    assert result["max_price"] == 300
    assert result["max_eta"] == 30
    assert "peanut" in result["allergens"]


def test_constraints_persist():

    previous = extract_constraints(
        "Vegetarian food under Rs 300 "
        "without peanuts"
    )

    result = extract_constraints(
        "Which one is cheapest?",
        previous,
    )

    assert result == previous


def test_budget_can_be_tightened():

    result = extract_constraints(
        "Keep it under Rs 150",
        {"max_price": 300},
    )

    assert result["max_price"] == 150


def test_budget_cannot_be_relaxed():

    result = extract_constraints(
        "Find something under Rs 500",
        {"max_price": 200},
    )

    assert result["max_price"] == 200


def test_allergens_accumulate():

    result = extract_constraints(
        "Also avoid dairy",
        {"allergens": ["peanut"]},
    )

    assert set(result["allergens"]) == {
        "peanut",
        "dairy",
    }


def test_tool_budget_override():

    result = enforce_search_constraints(
        {"max_price": 500},
        {"max_price": 200},
    )

    assert result["max_price"] == 200


def test_tool_diet_override():

    result = enforce_search_constraints(
        {"diet": "nonveg"},
        {"diet": "veg"},
    )

    assert result["diet"] == "veg"


def test_tool_allergen_override():

    result = enforce_search_constraints(
        {"allergens": []},
        {"allergens": ["peanut"]},
    )

    assert "peanut" in result["allergens"]


def test_tool_eta_override():

    result = enforce_search_constraints(
        {"max_eta": 60},
        {"max_eta": 30},
    )

    assert result["max_eta"] == 30


def test_jain_cannot_be_weakened():

    result = enforce_search_constraints(
        {"diet": "veg"},
        {"diet": "jain"},
    )

    assert result["diet"] == "jain"


def test_stricter_tool_budget_preserved():

    result = enforce_search_constraints(
        {"max_price": 100},
        {"max_price": 200},
    )

    assert result["max_price"] == 100
