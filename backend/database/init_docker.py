
import importlib
import pkgutil

from sqlalchemy import inspect

from backend.database.connection import (
    Base,
    engine,
    test_database_connection
)

import backend.models


def initialize_database():

    print("=" * 60)
    print("FinSight AI - Docker Database Initialization")
    print("=" * 60)

    connection = test_database_connection()

    if connection.get("status") != "connected":

        raise RuntimeError(
            "PostgreSQL connection failed."
        )

    print("[OK] PostgreSQL connected")

    # Register existing database models.

    for module in pkgutil.iter_modules(
        backend.models.__path__
    ):

        module_name = (
            f"backend.models.{module.name}"
        )

        importlib.import_module(module_name)

        print(f"[OK] Loaded {module_name}")

    # Register portfolio and authentication models.

    additional_models = [

        "backend.database.user_models",

        "backend.database.session_models",

        "backend.database.portfolio_models"

    ]

    for module_name in additional_models:

        importlib.import_module(module_name)

        print(f"[OK] Loaded {module_name}")

    # Create missing database tables.

    Base.metadata.create_all(
        bind=engine,
        checkfirst=True
    )

    inspector = inspect(engine)

    tables = inspector.get_table_names()

    required_tables = {

        "stocks",

        "historical_prices",

        "watchlists",

        "watchlist_items",

        "portfolios",

        "portfolio_holdings",

        "users",

        "refresh_sessions"

    }

    print("\nDatabase tables:")

    for table in sorted(tables):

        print(f"[OK] {table}")

    missing = required_tables - set(tables)

    if missing:

        raise RuntimeError(
            f"Missing required tables: {sorted(missing)}"
        )

    print("\nDatabase initialization successful.")


if __name__ == "__main__":

    initialize_database()
