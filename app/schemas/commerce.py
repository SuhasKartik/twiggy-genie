
from decimal import Decimal
from typing import Literal

from pydantic import (
    BaseModel,
    Field,
    field_validator,
)

from app.schemas.auth import (
    Diet,
    ALLERGENS,
    ALLERGEN_ALIASES,
)


class SearchRequest(BaseModel):

    query: str | None = Field(
        default=None,
        max_length=200,
    )

    cuisine: str | None = Field(
        default=None,
        max_length=100,
    )

    diet: Diet | None = None

    allergens: list[str] = Field(
        default_factory=list
    )

    max_price: Decimal | None = Field(
        default=None,
        gt=0,
    )

    max_eta: int | None = Field(
        default=None,
        gt=0,
    )

    min_rating: float = Field(
        default=0,
        ge=0,
        le=5,
    )

    min_spice: int = Field(
        default=0,
        ge=0,
        le=5,
    )

    max_spice: int = Field(
        default=5,
        ge=0,
        le=5,
    )

    sort_by: Literal[
        "rating", "price", "eta"
    ] = "rating"

    limit: int = Field(
        default=10,
        ge=1,
        le=50,
    )

    @field_validator("allergens")
    @classmethod
    def normalize_allergens(cls, values):

        result = set()

        for value in values:
            value = value.strip().lower()
            value = ALLERGEN_ALIASES.get(
                value, value
            )

            if value not in ALLERGENS:
                raise ValueError(
                    f"Unsupported allergen: {value}"
                )

            result.add(value)

        return sorted(result)
