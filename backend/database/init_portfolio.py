
from sqlalchemy import inspect

from backend.database.connection import (
    Base,
    engine,
    test_database_connection
)

from backend.database.portfolio_models import (
    Portfolio,
    PortfolioHolding
)


def initialize_portfolio_database():

    print("=" * 60)
    print("FINSIGHT AI - PORTFOLIO DATABASE")
    print("=" * 60)

    connection = test_database_connection()

    if connection["status"] != "connected":

        raise RuntimeError(
            connection.get(
                "error",
                "Database connection failed"
            )
        )

    print(
        f"Database: {connection['database']}"
    )

    print("Connection: SUCCESS")

    Base.metadata.create_all(
        bind=engine,
        tables=[
            Portfolio.__table__,
            PortfolioHolding.__table__
        ],
        checkfirst=True
    )

    inspector = inspect(engine)

    tables = inspector.get_table_names()

    required_tables = [
        "portfolios",
        "portfolio_holdings"
    ]

    for table in required_tables:

        if table not in tables:

            raise RuntimeError(
                f"Missing table: {table}"
            )

        print(f"[OK] {table}")

        columns = inspector.get_columns(table)

        for column in columns:

            print(
                f"    {column['name']}: "
                f"{column['type']}"
            )

    print("=" * 60)
    print("PORTFOLIO DATABASE INITIALIZED")
    print("=" * 60)


if __name__ == "__main__":

    initialize_portfolio_database()
