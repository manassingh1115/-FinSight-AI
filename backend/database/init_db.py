
from sqlalchemy import inspect

from backend.database.connection import (
    Base,
    engine,
    test_database_connection
)

from backend.models import (
    Stock,
    HistoricalPrice,
    Watchlist,
    WatchlistItem
)


def initialize_database():

    print("=" * 55)
    print("FinSight AI - Database Initialization")
    print("=" * 55)

    connection_status = test_database_connection()

    if connection_status["status"] != "connected":

        print("[ERROR] Database connection failed.")
        print(connection_status.get("error"))
        return False

    print("[SUCCESS] PostgreSQL connection established.")

    try:

        print("[INFO] Creating database tables...")

        Base.metadata.create_all(bind=engine)

        inspector = inspect(engine)

        tables = inspector.get_table_names(
            schema="public"
        )

        expected_tables = {
            "stocks",
            "historical_prices",
            "watchlists",
            "watchlist_items"
        }

        print("\nDatabase tables:")

        for table in sorted(tables):
            print(f"  [OK] {table}")

        missing_tables = expected_tables - set(tables)

        if missing_tables:

            print(
                "[ERROR] Missing tables:",
                missing_tables
            )

            return False

        print("\n" + "=" * 55)
        print("Database initialized successfully!")
        print(f"Required tables verified: {len(expected_tables)}")
        print("=" * 55)

        return True

    except Exception as exc:

        print("[ERROR] Database initialization failed.")
        print(type(exc).__name__)

        return False


if __name__ == "__main__":

    success = initialize_database()

    raise SystemExit(0 if success else 1)
