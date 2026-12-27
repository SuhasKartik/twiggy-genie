
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from app.config import settings
from app.database import engine, normalize_database_url


def check_connection(label, db_engine):
    with db_engine.connect() as connection:
        result = connection.execute(
            text("SELECT current_database(), current_schema()")
        ).one()

        print(f"{label}: SUCCESS")
        print(f"Database: {result[0]}")
        print(f"Schema: {result[1]}")


def main():
    direct_engine = create_engine(
        normalize_database_url(settings.DATABASE_URL_UNPOOLED),
        poolclass=NullPool,
    )

    try:
        check_connection("Pooled connection", engine)
        check_connection("Direct connection", direct_engine)
        print("\nAll database connection checks passed!")

    except Exception as error:
        print(f"Connection failed: {type(error).__name__}")
        raise SystemExit(1)

    finally:
        direct_engine.dispose()
        engine.dispose()


if __name__ == "__main__":
    main()
