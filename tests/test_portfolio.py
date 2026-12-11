
from datetime import date

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.database.connection import get_db
from backend.database.user_models import User
from backend.database.portfolio_models import Portfolio, PortfolioHolding
from backend.security.tokens import token_service
from backend.api.portfolio import router
from backend.services.market_data import market_service, MarketDataError


@pytest.fixture
def client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool
    )

    User.__table__.create(engine)
    Portfolio.__table__.create(engine)
    PortfolioHolding.__table__.create(engine)

    TestingSession = sessionmaker(
        bind=engine,
        autocommit=False,
        autoflush=False
    )

    with TestingSession() as session:
        for i in (1, 2):
            session.add(User(
                id=i,
                full_name=f"Test User {i}",
                email=f"user{i}@example.com",
                password_hash="unused-test-hash",
                is_active=True
            ))
        session.commit()

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    def mock_quote(symbol):
        prices = {
            "RELIANCE.NS": 1500,
            "TCS.NS": 3500,
            "INFY.NS": 1600,
            "AAPL": 200
        }

        if symbol not in prices:
            raise MarketDataError("Stock price unavailable")

        return {
            "symbol": symbol,
            "price": prices[symbol],
            "change_percent": 1.25,
            "date": str(date.today()),
            "price_type": "Daily closing price"
        }

    def mock_company(symbol):
        return {
            "symbol": symbol,
            "company_name": symbol,
            "currency": "INR" if symbol.endswith(".NS") else "USD",
            "sector": "Energy" if symbol == "RELIANCE.NS" else "Technology"
        }

    monkeypatch.setattr(market_service, "get_quote", mock_quote)
    monkeypatch.setattr(market_service, "get_company_info", mock_company)

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            test_client.headers["Authorization"] = (
                "Bearer " + token_service.create_access_token(1)
            )
            yield test_client
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def create_portfolio(client, name="Test Portfolio", currency="INR"):
    response = client.post(
        "/api/portfolios",
        json={
            "name": name,
            "description": "Automated test",
            "currency": currency
        }
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def add_holding(
    client,
    portfolio_id,
    symbol="RELIANCE.NS",
    quantity=100,
    purchase_price=1200
):
    return client.post(
        f"/api/portfolios/{portfolio_id}/holdings",
        json={
            "symbol": symbol,
            "quantity": quantity,
            "purchase_price": purchase_price,
            "purchase_date": str(date.today())
        }
    )


# PORTFOLIO MANAGEMENT


def test_portfolio_health(client):
    response = client.get("/api/portfolios/health")
    assert response.status_code == 200
    assert response.json()["status"] == "available"


def test_create_portfolio(client):
    assert create_portfolio(client) > 0


def test_list_portfolios(client):
    create_portfolio(client, "Portfolio One")
    create_portfolio(client, "Portfolio Two")

    response = client.get("/api/portfolios")
    assert response.status_code == 200
    assert response.json()["total"] == 2


def test_duplicate_portfolio(client):
    create_portfolio(client)

    response = client.post(
        "/api/portfolios",
        json={"name": "Test Portfolio", "currency": "INR"}
    )
    assert response.status_code == 409


def test_get_portfolio(client):
    pid = create_portfolio(client)
    response = client.get(f"/api/portfolios/{pid}")

    assert response.status_code == 200
    assert response.json()["id"] == pid
    assert response.json()["holdings"] == []


def test_portfolio_not_found(client):
    response = client.get("/api/portfolios/999999")
    assert response.status_code == 404


def test_update_portfolio(client):
    pid = create_portfolio(client)

    response = client.patch(
        f"/api/portfolios/{pid}",
        json={
            "name": "Updated Portfolio",
            "description": "Updated description"
        }
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Portfolio"


def test_delete_portfolio(client):
    pid = create_portfolio(client)
    assert client.delete(f"/api/portfolios/{pid}").status_code == 200
    assert client.get(f"/api/portfolios/{pid}").status_code == 404


def test_invalid_currency(client):
    response = client.post(
        "/api/portfolios",
        json={"name": "Invalid Currency", "currency": "XYZ"}
    )
    assert response.status_code == 422


# HOLDINGS MANAGEMENT


def test_add_holding(client):
    pid = create_portfolio(client)
    response = add_holding(client, pid)

    assert response.status_code == 201
    data = response.json()

    assert data["symbol"] == "RELIANCE.NS"
    assert data["quantity"] == 100
    assert data["invested_amount"] == 120000


def test_get_holdings(client):
    pid = create_portfolio(client)
    assert add_holding(client, pid).status_code == 201

    response = client.get(f"/api/portfolios/{pid}/holdings")
    assert response.status_code == 200
    assert response.json()["total"] == 1


def test_update_holding(client):
    pid = create_portfolio(client)
    response = add_holding(client, pid)
    assert response.status_code == 201

    hid = response.json()["id"]

    response = client.patch(
        f"/api/portfolios/{pid}/holdings/{hid}",
        json={"quantity": 150}
    )

    assert response.status_code == 200
    assert response.json()["quantity"] == 150
    assert response.json()["invested_amount"] == 180000


def test_remove_holding(client):
    pid = create_portfolio(client)
    response = add_holding(client, pid)
    assert response.status_code == 201

    hid = response.json()["id"]

    response = client.delete(
        f"/api/portfolios/{pid}/holdings/{hid}"
    )
    assert response.status_code == 200

    response = client.get(f"/api/portfolios/{pid}/holdings")
    assert response.json()["total"] == 0


def test_negative_quantity(client):
    pid = create_portfolio(client)
    assert add_holding(client, pid, quantity=-10).status_code == 422


def test_zero_purchase_price(client):
    pid = create_portfolio(client)
    assert add_holding(client, pid, purchase_price=0).status_code == 422


def test_currency_mismatch(client):
    pid = create_portfolio(client)
    assert add_holding(client, pid, symbol="AAPL").status_code == 400


def test_usd_portfolio(client):
    pid = create_portfolio(client, currency="USD")

    response = add_holding(
        client, pid,
        symbol="AAPL",
        quantity=10,
        purchase_price=180
    )
    assert response.status_code == 201


def test_holding_not_found(client):
    pid = create_portfolio(client)

    response = client.delete(
        f"/api/portfolios/{pid}/holdings/999999"
    )
    assert response.status_code == 404


def test_holding_isolation(client):
    first = create_portfolio(client, "First Portfolio")
    second = create_portfolio(client, "Second Portfolio")

    response = add_holding(client, first)
    assert response.status_code == 201

    hid = response.json()["id"]

    response = client.delete(
        f"/api/portfolios/{second}/holdings/{hid}"
    )
    assert response.status_code == 404


def test_currency_change_with_holdings(client):
    pid = create_portfolio(client)
    assert add_holding(client, pid).status_code == 201

    response = client.patch(
        f"/api/portfolios/{pid}",
        json={"currency": "USD"}
    )
    assert response.status_code == 400


# PORTFOLIO ANALYTICS


def test_portfolio_analytics(client):
    pid = create_portfolio(client)
    assert add_holding(client, pid).status_code == 201

    response = client.get(f"/api/portfolios/{pid}/analytics")
    assert response.status_code == 200

    data = response.json()
    summary = data["summary"]

    assert data["status"] == "complete"
    assert summary["total_invested"] == 120000
    assert summary["current_value"] == 150000
    assert summary["total_profit_loss"] == 30000
    assert summary["return_percent"] == 25


def test_stock_allocation(client):
    pid = create_portfolio(client)
    assert add_holding(client, pid).status_code == 201

    assert add_holding(
        client, pid,
        symbol="TCS.NS",
        quantity=20,
        purchase_price=3000
    ).status_code == 201

    response = client.get(f"/api/portfolios/{pid}/allocation")
    assert response.status_code == 200

    allocation = response.json()["stock_allocation"]
    assert len(allocation) == 2

    total = sum(item["allocation_percent"] for item in allocation)
    assert total == pytest.approx(100)


def test_sector_allocation(client):
    pid = create_portfolio(client)
    assert add_holding(client, pid).status_code == 201

    assert add_holding(
        client, pid,
        symbol="INFY.NS",
        quantity=50,
        purchase_price=1400
    ).status_code == 201

    response = client.get(f"/api/portfolios/{pid}/allocation")
    assert response.status_code == 200

    sectors = response.json()["sector_allocation"]
    assert len(sectors) == 2
    assert sum(
        item["allocation_percent"] for item in sectors
    ) == pytest.approx(100)


def test_empty_portfolio_analytics(client):
    pid = create_portfolio(client)

    response = client.get(f"/api/portfolios/{pid}/analytics")
    assert response.status_code == 200

    summary = response.json()["summary"]

    assert summary["total_holdings"] == 0
    assert summary["total_invested"] == 0
    assert summary["current_value"] == 0
    assert summary["return_percent"] is None


def test_portfolio_performance(client):
    pid = create_portfolio(client)
    assert add_holding(client, pid).status_code == 201

    response = client.get(f"/api/portfolios/{pid}/performance")
    assert response.status_code == 200

    data = response.json()
    assert data["best_performer"] is not None
    assert data["worst_performer"] is not None
    assert data["summary"]["return_percent"] == 25


def test_market_data_failure(client, monkeypatch):
    pid = create_portfolio(client)

    def failed_quote(symbol):
        raise MarketDataError("Provider unavailable")

    monkeypatch.setattr(market_service, "get_quote", failed_quote)

    response = add_holding(client, pid)
    assert response.status_code == 502


def test_partial_valuation(client, monkeypatch):
    pid = create_portfolio(client)

    assert add_holding(client, pid).status_code == 201

    assert add_holding(
        client, pid,
        symbol="TCS.NS",
        quantity=20,
        purchase_price=3000
    ).status_code == 201

    original_quote = market_service.get_quote

    def partial_quote(symbol):
        if symbol == "TCS.NS":
            raise MarketDataError("Price unavailable")
        return original_quote(symbol)

    monkeypatch.setattr(market_service, "get_quote", partial_quote)

    response = client.get(f"/api/portfolios/{pid}/analytics")
    assert response.status_code == 200

    data = response.json()
    summary = data["summary"]

    assert data["status"] == "partial"
    assert summary["current_value"] is None
    assert summary["total_profit_loss"] is None
    assert summary["valued_holdings"] == 1
    assert summary["unavailable_holdings"] == 1
    assert summary["valued_current_value"] == 150000


def test_multiple_purchase_lots(client):
    pid = create_portfolio(client)

    assert add_holding(client, pid).status_code == 201

    assert add_holding(
        client, pid,
        quantity=50,
        purchase_price=1300
    ).status_code == 201

    response = client.get(f"/api/portfolios/{pid}/analytics")
    assert response.status_code == 200

    data = response.json()

    assert data["summary"]["total_holdings"] == 2
    assert data["summary"]["total_invested"] == 185000
    assert data["summary"]["current_value"] == 225000
    assert len(data["stock_allocation"]) == 1


# AUTHENTICATION AND OWNERSHIP


def test_portfolio_requires_authentication(client):
    client.headers.pop("Authorization", None)
    assert client.get("/api/portfolios").status_code == 401


def test_cross_account_portfolio(client):
    pid = create_portfolio(client)

    holding = add_holding(client, pid)
    assert holding.status_code == 201

    hid = holding.json()["id"]

    client.headers["Authorization"] = (
        "Bearer " + token_service.create_access_token(2)
    )

    base = f"/api/portfolios/{pid}"

    for suffix in (
        "",
        "/holdings",
        "/analytics",
        "/allocation",
        "/performance"
    ):
        assert client.get(base + suffix).status_code == 404

    assert client.patch(
        base, json={"name": "Unauthorized"}
    ).status_code == 404

    assert client.delete(base).status_code == 404

    assert client.delete(
        f"{base}/holdings/{hid}"
    ).status_code == 404

    assert client.patch(
        f"{base}/holdings/{hid}",
        json={"quantity": 200}
    ).status_code == 404

    assert add_holding(client, pid).status_code == 404

    assert client.get("/api/portfolios").json()["total"] == 0

    # Different owners can use the same portfolio name.
    create_portfolio(client)

    client.headers["Authorization"] = (
        "Bearer " + token_service.create_access_token(1)
    )

    assert client.get(base).status_code == 200
    assert client.get(base + "/holdings").json()["total"] == 1
