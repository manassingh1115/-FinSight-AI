
from datetime import date
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, func, inspect, text
from sqlalchemy.orm import sessionmaker

from backend.main import app
from backend.database.connection import Base, DATABASE_URL, get_db
from backend.database.user_models import User
from backend.security.tokens import token_service

from backend.models import (
    Stock,
    HistoricalPrice,
    Watchlist,
    WatchlistItem
)

from backend.services.storage import storage_service
from backend.services.market_data import market_service


# TEST DATABASE CONFIGURATION

TEST_DATABASE_URL = DATABASE_URL.set(
    database="finsight_ai_test"
)

test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True
)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False
)


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():

    # Never modify the main application database.
    with test_engine.connect() as connection:
        database_name = connection.execute(
            text("SELECT current_database()")
        ).scalar()

        assert database_name == "finsight_ai_test"

    Base.metadata.create_all(bind=test_engine)

    # Update existing test tables for resource ownership.
    with test_engine.begin() as conn:

        assert conn.execute(
            text("SELECT current_database()")
        ).scalar() == "finsight_ai_test"

        for table in ("portfolios", "watchlists"):

            conn.execute(text(
                f"ALTER TABLE {table} "
                "ADD COLUMN IF NOT EXISTS "
                "owner_id INTEGER REFERENCES users(id)"
            ))

            for constraint in inspect(conn).get_unique_constraints(table):

                if constraint["column_names"] == ["name"]:

                    name = conn.dialect.identifier_preparer.quote(
                        constraint["name"]
                    )

                    conn.execute(text(
                        f"ALTER TABLE {table} "
                        f"DROP CONSTRAINT {name}"
                    ))

            for index in inspect(conn).get_indexes(table):

                if (
                    index.get("unique")
                    and index.get("column_names") == ["name"]
                    and not index.get("duplicates_constraint")
                ):

                    name = conn.dialect.identifier_preparer.quote(
                        index["name"]
                    )

                    conn.execute(text(
                        f"DROP INDEX {name}"
                    ))

            conn.execute(text(
                f"CREATE UNIQUE INDEX IF NOT EXISTS "
                f"uq_{table}_owner_name "
                f"ON {table}(owner_id, name)"
            ))

    yield

    test_engine.dispose()


@pytest.fixture
def db():

    connection = test_engine.connect()
    transaction = connection.begin()

    session = TestingSessionLocal(
        bind=connection,
        join_transaction_mode="create_savepoint"
    )

    try:
        yield session

    finally:
        session.close()

        if transaction.is_active:
            transaction.rollback()

        connection.close()


@pytest.fixture
def client(db):

    user = User(
        full_name="Test User",
        email=f"{uuid4().hex}@example.com",
        password_hash="unused-test-hash",
        is_active=True
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = token_service.create_access_token(user.id)

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    try:

        with TestClient(app) as test_client:

            test_client.headers["Authorization"] = (
                "Bearer " + token
            )

            yield test_client

    finally:

        app.dependency_overrides.pop(get_db, None)


@pytest.fixture
def sample_stock(db):

    stock = Stock(
        symbol=f"TEST{uuid4().hex[:10].upper()}",
        company_name="Test Company",
        exchange="TEST",
        sector="Technology",
        currency="USD"
    )

    db.add(stock)
    db.commit()
    db.refresh(stock)

    return stock


@pytest.fixture
def sample_watchlist(client):

    response = client.post(
        "/api/watchlists",
        json={
            "name": f"Test Watchlist {uuid4().hex}",
            "description": "Automated testing"
        }
    )

    assert response.status_code == 201, response.text

    return response.json()


# DATABASE TESTS


def test_database_connection():

    with test_engine.connect() as connection:

        result = connection.execute(
            text("SELECT 1")
        ).scalar()

        assert result == 1


def test_database_tables():

    tables = inspect(test_engine).get_table_names()

    expected_tables = {
        "stocks",
        "historical_prices",
        "watchlists",
        "watchlist_items",
        "users",
        "portfolios",
        "portfolio_holdings"
    }

    assert expected_tables.issubset(set(tables))


def test_stock_creation(db, sample_stock):

    stock = db.scalar(
        select(Stock).where(
            Stock.symbol == sample_stock.symbol
        )
    )

    assert stock is not None
    assert stock.company_name == "Test Company"


def test_duplicate_stock_prevention(db, sample_stock):

    first = storage_service.get_or_create_stock(
        db,
        sample_stock.symbol
    )

    second = storage_service.get_or_create_stock(
        db,
        sample_stock.symbol
    )

    assert first.id == second.id


def test_history_storage(db, sample_stock, monkeypatch):

    def mock_history(symbol, period):

        return {
            "symbol": symbol,
            "period": period,
            "data": [
                {
                    "date": "2026-01-02",
                    "open": 100.0,
                    "high": 110.0,
                    "low": 95.0,
                    "close": 105.0,
                    "adjusted_close": 105.0,
                    "volume": 100000
                }
            ]
        }

    monkeypatch.setattr(
        market_service,
        "get_history",
        mock_history
    )

    result = storage_service.sync_history(
        db,
        sample_stock.symbol,
        "1mo"
    )

    assert result["status"] == "success"
    assert result["records_processed"] == 1
    assert result["total_stored_records"] == 1


def test_history_duplicate_prevention(
    db,
    sample_stock,
    monkeypatch
):

    def mock_history(symbol, period):

        return {
            "data": [
                {
                    "date": "2026-01-02",
                    "open": 100.0,
                    "high": 110.0,
                    "low": 95.0,
                    "close": 105.0,
                    "adjusted_close": 105.0,
                    "volume": 100000
                }
            ]
        }

    monkeypatch.setattr(
        market_service,
        "get_history",
        mock_history
    )

    storage_service.sync_history(
        db,
        sample_stock.symbol,
        "1mo"
    )

    storage_service.sync_history(
        db,
        sample_stock.symbol,
        "1mo"
    )

    count = db.scalar(
        select(func.count(HistoricalPrice.id)).where(
            HistoricalPrice.stock_id == sample_stock.id
        )
    )

    assert count == 1


def test_stored_history(db, sample_stock):

    price = HistoricalPrice(
        stock_id=sample_stock.id,
        date=date(2026, 1, 2),
        open=100.0,
        high=110.0,
        low=95.0,
        close=105.0,
        adjusted_close=105.0,
        volume=100000
    )

    db.add(price)
    db.commit()

    result = storage_service.get_stored_history(
        db,
        sample_stock.symbol
    )

    assert result["total_records"] == 1
    assert result["data"][0]["close"] == 105.0


def test_database_stats(client, sample_stock):

    response = client.get("/api/database/stats")

    assert response.status_code == 200
    assert response.json()["total_stocks"] >= 1


# WATCHLIST TESTS


def test_create_watchlist(sample_watchlist):

    assert sample_watchlist["id"] is not None
    assert sample_watchlist["total_stocks"] == 0


def test_get_watchlist(client, sample_watchlist):

    watchlist_id = sample_watchlist["id"]

    response = client.get(
        f"/api/watchlists/{watchlist_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == watchlist_id


def test_duplicate_watchlist(client, sample_watchlist):

    response = client.post(
        "/api/watchlists",
        json={
            "name": sample_watchlist["name"]
        }
    )

    assert response.status_code == 409


def test_update_watchlist(client, sample_watchlist):

    watchlist_id = sample_watchlist["id"]
    new_name = f"Updated {uuid4().hex}"

    response = client.patch(
        f"/api/watchlists/{watchlist_id}",
        json={
            "name": new_name,
            "description": "Updated description"
        }
    )

    assert response.status_code == 200
    assert response.json()["name"] == new_name


def test_add_stock(
    client,
    sample_watchlist,
    sample_stock
):

    watchlist_id = sample_watchlist["id"]

    response = client.post(
        f"/api/watchlists/{watchlist_id}/stocks",
        json={
            "symbol": sample_stock.symbol
        }
    )

    assert response.status_code == 201

    result = client.get(
        f"/api/watchlists/{watchlist_id}"
    )

    assert result.status_code == 200
    assert result.json()["total_stocks"] == 1


def test_duplicate_watchlist_stock(
    client,
    sample_watchlist,
    sample_stock
):

    watchlist_id = sample_watchlist["id"]

    url = f"/api/watchlists/{watchlist_id}/stocks"

    payload = {
        "symbol": sample_stock.symbol
    }

    first = client.post(url, json=payload)
    second = client.post(url, json=payload)

    assert first.status_code == 201
    assert second.status_code == 409


def test_remove_stock(
    client,
    sample_watchlist,
    sample_stock
):

    watchlist_id = sample_watchlist["id"]
    symbol = sample_stock.symbol

    response = client.post(
        f"/api/watchlists/{watchlist_id}/stocks",
        json={"symbol": symbol}
    )

    assert response.status_code == 201

    response = client.delete(
        f"/api/watchlists/{watchlist_id}/stocks/{symbol}"
    )

    assert response.status_code == 200

    result = client.get(
        f"/api/watchlists/{watchlist_id}"
    )

    assert result.status_code == 200
    assert result.json()["total_stocks"] == 0


def test_delete_watchlist(client, sample_watchlist):

    watchlist_id = sample_watchlist["id"]

    response = client.delete(
        f"/api/watchlists/{watchlist_id}"
    )

    assert response.status_code == 200

    response = client.get(
        f"/api/watchlists/{watchlist_id}"
    )

    assert response.status_code == 404


def test_invalid_watchlist(client):

    response = client.get(
        "/api/watchlists/2147483647"
    )

    assert response.status_code == 404


def test_watchlist_performance(
    client,
    sample_watchlist,
    sample_stock,
    monkeypatch
):

    watchlist_id = sample_watchlist["id"]

    response = client.post(
        f"/api/watchlists/{watchlist_id}/stocks",
        json={
            "symbol": sample_stock.symbol
        }
    )

    assert response.status_code == 201

    def mock_quote(symbol):

        return {
            "symbol": symbol,
            "price": 105.0,
            "change": 5.0,
            "change_percent": 5.0
        }

    monkeypatch.setattr(
        market_service,
        "get_quote",
        mock_quote
    )

    response = client.get(
        f"/api/watchlists/{watchlist_id}/performance"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total_stocks"] == 1
    assert result["gainers"] == 1
    assert result["losers"] == 0
    assert result["average_change_percent"] == 5.0


# AUTHENTICATION AND OWNERSHIP TESTS


def test_watchlist_requires_authentication(client):

    client.headers.pop("Authorization", None)

    response = client.get("/api/watchlists")

    assert response.status_code == 401


def test_cross_account_watchlist(
    client,
    db,
    sample_watchlist
):

    original_token = client.headers["Authorization"]

    other_user = User(
        full_name="Other Test User",
        email=f"{uuid4().hex}@example.com",
        password_hash="unused-test-hash",
        is_active=True
    )

    db.add(other_user)
    db.commit()
    db.refresh(other_user)

    client.headers["Authorization"] = (
        "Bearer "
        + token_service.create_access_token(other_user.id)
    )

    base = f"/api/watchlists/{sample_watchlist['id']}"

    # Another user cannot read the watchlist.
    assert client.get(base).status_code == 404

    # Another user cannot view its performance.
    assert client.get(
        base + "/performance"
    ).status_code == 404

    # Another user cannot update it.
    assert client.patch(
        base,
        json={"name": "Unauthorized"}
    ).status_code == 404

    # Another user cannot delete it.
    assert client.delete(base).status_code == 404

    # Another user cannot add stocks.
    assert client.post(
        base + "/stocks",
        json={"symbol": "AAPL"}
    ).status_code == 404

    # Different owners can use the same watchlist name.
    response = client.post(
        "/api/watchlists",
        json={
            "name": sample_watchlist["name"]
        }
    )

    assert response.status_code == 201

    # The original owner retains access.
    client.headers["Authorization"] = original_token

    response = client.get(base)

    assert response.status_code == 200
    assert response.json()["id"] == sample_watchlist["id"]
