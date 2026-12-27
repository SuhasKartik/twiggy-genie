
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


Diet = Literal["veg", "jain", "eggetarian", "nonveg"]

CITIES = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "mumbai": "Mumbai",
    "delhi": "Delhi",
    "hyderabad": "Hyderabad",
    "chennai": "Chennai",
    "pune": "Pune",
}

ALLERGENS = {
    "dairy", "egg", "gluten", "peanut",
    "shellfish", "soy", "tree_nut",
}

ALLERGEN_ALIASES = {
    "peanuts": "peanut",
    "eggs": "egg",
    "tree nuts": "tree_nut",
    "tree_nuts": "tree_nut",
    "milk": "dairy",
    "soya": "soy",
}


class ProfileInput(BaseModel):
    diet: Diet = "nonveg"
    allergens: list[str] = Field(default_factory=list)
    city: str
    budget: Decimal = Field(
        default=Decimal("500.00"),
        gt=0,
        max_digits=10,
        decimal_places=2,
    )

    @field_validator("city")
    @classmethod
    def validate_city(cls, value: str) -> str:
        city = CITIES.get(value.strip().lower())

        if city is None:
            raise ValueError("Unsupported city")

        return city

    @field_validator("allergens")
    @classmethod
    def validate_allergens(cls, values):
        result = set()

        for value in values:
            value = value.strip().lower()
            value = ALLERGEN_ALIASES.get(value, value)

            if value not in ALLERGENS:
                raise ValueError(
                    f"Unsupported allergen: {value}"
                )

            result.add(value)

        return sorted(result)


class SignupRequest(ProfileInput):
    name: str = Field(min_length=1, max_length=100)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    address: str = Field(default="", max_length=1000)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = value.strip().lower()

        if (
            value.count("@") != 1
            or not all(value.split("@"))
            or any(c.isspace() for c in value)
        ):
            raise ValueError("Invalid email address")

        return value


class LoginRequest(BaseModel):
    email: str = Field(max_length=255)
    password: str = Field(min_length=1, max_length=128)


class EvalTokenRequest(ProfileInput):
    pass


class ProfileUpdate(ProfileInput):
    address: str = Field(default="", max_length=1000)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    email: str
    city: str
    address: str
    diet: Diet
    allergens: list[str]
    budget: Decimal
    is_eval_user: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse
