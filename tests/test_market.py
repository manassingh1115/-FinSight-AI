
from fastapi.testclient import TestClient

from backend.main import app
from backend.services.market_data import (
    market_service,
    MarketDataError,
    safe_number
)


client = TestClient(app)


def test_home():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["project"] == "FinSight AI"


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_stock_quote(monkeypatch):

    def mock_quote(symbol):
        return {
            "symbol": symbol,
            "price": 1500.0,
            "change": 20.0,
            "change_percent": 1.35
        }

    monkeypatch.setattr(
        market_service,
        "get_quote",
        mock_quote
    )

    response = client.get(
        "/api/market/quote/RELIANCE.NS"
    )

    assert response.status_code == 200
    assert response.json()["symbol"] == "RELIANCE.NS"
    assert response.json()["price"] == 1500.0


def test_stock_history(monkeypatch):

    def mock_history(symbol, period):
        return {
            "symbol": symbol,
            "period": period,
            "total_records": 1,
            "data": [
                {
                    "date": "2026-01-01",
                    "close": 1500.0
                }
            ]
        }

    monkeypatch.setattr(
        market_service,
        "get_history",
        mock_history
    )

    response = client.get(
        "/api/market/history/TCS.NS?period=1mo"
    )

    assert response.status_code == 200
    assert response.json()["total_records"] == 1
    assert response.json()["period"] == "1mo"


def test_invalid_period():

    response = client.get(
        "/api/market/history/AAPL?period=invalid"
    )

    assert response.status_code == 422


def test_company_information(monkeypatch):

    def mock_company(symbol):
        return {
            "symbol": symbol,
            "company_name": "Apple Inc.",
            "sector": "Technology"
        }

    monkeypatch.setattr(
        market_service,
        "get_company_info",
        mock_company
    )

    response = client.get(
        "/api/market/company/AAPL"
    )

    assert response.status_code == 200
    assert response.json()["sector"] == "Technology"


def test_market_overview(monkeypatch):

    monkeypatch.setattr(
        market_service,
        "get_market_overview",
        lambda: {
            "total_indices": 1,
            "indices": [
                {
                    "name": "NIFTY 50",
                    "symbol": "^NSEI",
                    "status": "available"
                }
            ]
        }
    )

    response = client.get(
        "/api/market/overview"
    )

    assert response.status_code == 200
    assert response.json()["total_indices"] == 1


def test_stock_search(monkeypatch):

    def mock_search(query):
        return {
            "query": query,
            "total_results": 1,
            "results": [
                {
                    "symbol": "TCS.NS",
                    "name": "Tata Consultancy Services"
                }
            ]
        }

    monkeypatch.setattr(
        market_service,
        "search_stocks",
        mock_search
    )

    response = client.get(
        "/api/market/search?q=Tata"
    )

    assert response.status_code == 200
    assert response.json()["total_results"] == 1


def test_provider_error(monkeypatch):

    def mock_error(symbol):
        raise MarketDataError("Data unavailable")

    monkeypatch.setattr(
        market_service,
        "get_quote",
        mock_error
    )

    response = client.get(
        "/api/market/quote/INVALID"
    )

    assert response.status_code == 502
    assert response.json()["detail"] == "Data unavailable"


def test_safe_number():

    assert safe_number(float("nan")) is None
    assert safe_number(float("inf")) is None
    assert safe_number(None) is None
    assert safe_number("invalid") is None
    assert safe_number("123.5") == 123.5
