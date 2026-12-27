
import json
from pathlib import Path

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert

from app.database import SessionLocal
from app.models import Restaurant, Dish


DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def load_json(filename):
    with open(DATA_DIR / filename, encoding="utf-8") as file:
        return json.load(file)


def seed_database():
    restaurants = load_json("restaurants.json")
    dishes = load_json("dishes.json")

    if len(restaurants) != 120:
        raise ValueError("Expected 120 restaurants")

    if len(dishes) != 3000:
        raise ValueError("Expected 3000 dishes")

    restaurant_ids = {r["id"] for r in restaurants}
    dish_ids = {d["id"] for d in dishes}

    if len(restaurant_ids) != 120:
        raise ValueError("Duplicate restaurant IDs")

    if len(dish_ids) != 3000:
        raise ValueError("Duplicate dish IDs")

    if not all(
        d["restaurant_id"] in restaurant_ids
        for d in dishes
    ):
        raise ValueError("Invalid restaurant references")

    print("Dataset validation passed.")
    print("Seeding restaurants...")

    with SessionLocal.begin() as db:

        stmt = insert(Restaurant).values(restaurants)

        db.execute(
            stmt.on_conflict_do_nothing(
                index_elements=["id"]
            )
        )

        print("Seeding dishes...")

        batch_size = 250

        for start in range(0, len(dishes), batch_size):
            batch = dishes[start:start + batch_size]

            stmt = insert(Dish).values(batch)

            db.execute(
                stmt.on_conflict_do_nothing(
                    index_elements=["id"]
                )
            )

            print(
                f"Processed {min(start + batch_size, len(dishes))}"
                f"/{len(dishes)} dishes"
            )

    with SessionLocal() as db:

        restaurant_count = db.scalar(
            select(func.count()).select_from(Restaurant)
        )

        dish_count = db.scalar(
            select(func.count()).select_from(Dish)
        )

        city_count = db.scalar(
            select(func.count(func.distinct(Restaurant.city)))
        )

        print("\n=== DATABASE VERIFICATION ===")
        print(f"Restaurants: {restaurant_count}")
        print(f"Dishes: {dish_count}")
        print(f"Cities: {city_count}")

        if (restaurant_count, dish_count, city_count) != (
            120, 3000, 6
        ):
            raise RuntimeError("Unexpected database counts")

        print("SUCCESS: Catalogue seeded!")


if __name__ == "__main__":
    seed_database()
