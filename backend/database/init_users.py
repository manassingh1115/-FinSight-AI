
from sqlalchemy import inspect

from backend.database.connection import (
    Base,
    engine,
    test_database_connection
)

from backend.database.user_models import User
from backend.database.session_models import RefreshSession


def initialize_users():

    connection = test_database_connection()

    if connection.get("status") != "connected":

        raise RuntimeError(
            "Database connection failed."
        )

    Base.metadata.create_all(
        bind=engine,
        tables=[
            User.__table__,
            RefreshSession.__table__
        ],
        checkfirst=True
    )

    tables = inspect(engine).get_table_names()

    assert "users" in tables
    assert "refresh_sessions" in tables

    print("[OK] PostgreSQL connected")
    print("[OK] Users table available")
    print("[OK] Refresh sessions table available")

    print("\nDATABASE TABLES:")

    for table in tables:

        print(f" - {table}")

    print("\nAUTHENTICATION DATABASE READY")


if __name__ == "__main__":

    initialize_users()
