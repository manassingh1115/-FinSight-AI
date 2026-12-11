
import numpy as np
import pandas as pd
import pytest

from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.analysis import router

from backend.services.technical_analysis import (
    technical_service,
    TechnicalAnalysisError
)

from backend.services.volume_analysis import (
    volume_service
)

from backend.services.advanced_trend_analysis import (
    advanced_service
)

from backend.services.signal_analysis import (
    signal_service
)

from backend.services.fundamental_engine import (
    fundamental_service,
    FundamentalAnalysisError
)

from backend.services.financial_intelligence import (
    intelligence_service
)


# =========================================
# TEST APPLICATION
# =========================================

app = FastAPI()
app.include_router(router)

client = TestClient(app)


# =========================================
# SYNTHETIC MARKET DATA
# =========================================

@pytest.fixture
def historical_records():

    dates = pd.bdate_range(
        start="2024-01-01",
        periods=260
    )

    records = []

    for i, date in enumerate(dates):

        price = 100.0 + i * 0.5

        records.append({
            "date": date.strftime("%Y-%m-%d"),
            "open": price - 0.5,
            "high": price + 2,
            "low": price - 2,
            "close": price,
            "volume": 1000000 + i * 1000
        })

    return records


# =========================================
# SYNTHETIC COMPANY DATA
# =========================================

@pytest.fixture
def company_info():

    return {
        "longName": "Test Technology Ltd.",
        "sector": "Technology",
        "industry": "Software",
        "country": "India",
        "quoteType": "EQUITY",
        "currency": "INR",
        "financialCurrency": "INR",

        "marketCap": 1000000000,
        "enterpriseValue": 1100000000,

        "trailingPE": 18,
        "forwardPE": 16,
        "priceToBook": 2,
        "trailingPegRatio": 0.8,
        "priceToSalesTrailing12Months": 2,

        "trailingEps": 10,
        "forwardEps": 12,

        "returnOnEquity": 0.20,
        "returnOnAssets": 0.10,
        "profitMargins": 0.18,
        "operatingMargins": 0.25,
        "grossMargins": 0.45,

        "totalDebt": 50000000,
        "totalCash": 30000000,
        "debtToEquity": 40,

        "currentRatio": 2,
        "quickRatio": 1.5,

        "revenueGrowth": 0.15,
        "earningsGrowth": 0.20,

        "totalRevenue": 500000000,
        "freeCashflow": 80000000,
        "operatingCashflow": 100000000,

        "dividendRate": 2,
        "currentPrice": 100,
        "payoutRatio": 0.25
    }


# =========================================
# DATA PREPROCESSING TESTS
# =========================================

def test_prepare_data(historical_records):

    df = technical_service.prepare_data(
        historical_records
    )

    assert len(df) == 260

    assert df["close"].iloc[0] == 100

    assert df["date"].is_monotonic_increasing


def test_empty_historical_data():

    with pytest.raises(TechnicalAnalysisError):

        technical_service.prepare_data([])


def test_missing_required_columns():

    with pytest.raises(TechnicalAnalysisError):

        technical_service.prepare_data([
            {"close": 100}
        ])


def test_duplicate_dates(historical_records):

    records = historical_records + [
        historical_records[0]
    ]

    df = technical_service.prepare_data(
        records
    )

    assert len(df) == 260


def test_invalid_price_removal(historical_records):

    records = historical_records.copy()

    records.append({
        "date": "2030-01-01",
        "open": -100,
        "high": -90,
        "low": -110,
        "close": -100,
        "volume": 1000
    })

    df = technical_service.prepare_data(
        records
    )

    assert len(df) == 260

    assert (df["close"] > 0).all()


# =========================================
# TREND INDICATOR TESTS
# =========================================

def test_sma():

    prices = pd.Series(
        [10, 20, 30, 40, 50],
        dtype=float
    )

    result = technical_service.calculate_sma(
        prices, 3
    )

    assert result.iloc[-1] == pytest.approx(40)


def test_ema():

    prices = pd.Series(
        [10.0] * 30
    )

    result = technical_service.calculate_ema(
        prices, 12
    )

    assert result.iloc[-1] == pytest.approx(10)


def test_macd_constant_price():

    prices = pd.Series(
        [100.0] * 60
    )

    macd, signal, histogram = (
        technical_service.calculate_macd(
            prices
        )
    )

    assert macd.iloc[-1] == pytest.approx(0)

    assert signal.iloc[-1] == pytest.approx(0)

    assert histogram.iloc[-1] == pytest.approx(0)


# =========================================
# MOMENTUM INDICATOR TESTS
# =========================================

def test_rsi_increasing_prices():

    prices = pd.Series(
        range(100, 150),
        dtype=float
    )

    result = technical_service.calculate_rsi(
        prices
    )

    assert result.iloc[-1] == pytest.approx(100)


def test_rsi_decreasing_prices():

    prices = pd.Series(
        range(150, 100, -1),
        dtype=float
    )

    result = technical_service.calculate_rsi(
        prices
    )

    assert result.iloc[-1] == pytest.approx(0)


def test_rsi_constant_prices():

    prices = pd.Series(
        [100.0] * 50
    )

    result = technical_service.calculate_rsi(
        prices
    )

    assert result.iloc[-1] == pytest.approx(50)


def test_stochastic():

    high = pd.Series([110.0] * 30)
    low = pd.Series([90.0] * 30)
    close = pd.Series([105.0] * 30)

    k, d = technical_service.calculate_stochastic(
        high, low, close
    )

    assert k.iloc[-1] == pytest.approx(75)

    assert d.iloc[-1] == pytest.approx(75)


# =========================================
# VOLATILITY TESTS
# =========================================

def test_bollinger_constant_prices():

    prices = pd.Series(
        [100.0] * 30
    )

    middle, upper, lower = (
        technical_service.calculate_bollinger_bands(
            prices
        )
    )

    assert middle.iloc[-1] == pytest.approx(100)

    assert upper.iloc[-1] == pytest.approx(100)

    assert lower.iloc[-1] == pytest.approx(100)


def test_atr():

    high = pd.Series([110.0] * 30)
    low = pd.Series([90.0] * 30)
    close = pd.Series([100.0] * 30)

    atr = technical_service.calculate_atr(
        high, low, close
    )

    assert atr.iloc[-1] == pytest.approx(20)


def test_historical_volatility():

    prices = pd.Series(
        [100.0] * 40
    )

    result = (
        technical_service
        .calculate_historical_volatility(
            prices
        )
    )

    assert result.iloc[-1] == pytest.approx(0)


# =========================================
# VOLUME INDICATOR TESTS
# =========================================

def test_obv():

    close = pd.Series(
        [100, 110, 105, 105, 120],
        dtype=float
    )

    volume = pd.Series(
        [1000, 2000, 1500, 3000, 4000],
        dtype=float
    )

    result = volume_service.calculate_obv(
        close, volume
    )

    assert result.tolist() == [
        0, 2000, 500, 500, 4500
    ]


def test_vwap():

    prices = pd.Series([100.0, 200.0])

    volume = pd.Series([1000.0, 3000.0])

    result = volume_service.calculate_vwap(
        prices,
        prices,
        prices,
        volume,
        window=2
    )

    assert result.iloc[-1] == pytest.approx(175)


def test_relative_volume():

    volume = pd.Series(
        [1000.0] * 20 + [2500.0]
    )

    result = (
        volume_service.calculate_relative_volume(
            volume
        )
    )

    assert result.iloc[-1] == pytest.approx(2.5)


def test_money_flow_index():

    prices = pd.Series(
        range(100, 150),
        dtype=float
    )

    volume = pd.Series(
        [1000.0] * len(prices)
    )

    result = volume_service.calculate_mfi(
        prices + 2,
        prices - 2,
        prices,
        volume
    )

    assert result.iloc[-1] == pytest.approx(100)


def test_chaikin_money_flow():

    high = pd.Series([110.0] * 30)
    low = pd.Series([90.0] * 30)
    close = pd.Series([105.0] * 30)
    volume = pd.Series([1000.0] * 30)

    result = volume_service.calculate_cmf(
        high, low, close, volume
    )

    assert result.iloc[-1] == pytest.approx(0.5)


# =========================================
# ADVANCED TREND TESTS
# =========================================

def test_adx_uptrend():

    prices = pd.Series(
        range(100, 160),
        dtype=float
    )

    plus, minus, dx, adx = (
        advanced_service.calculate_adx(
            prices + 2,
            prices - 2,
            prices
        )
    )

    assert plus.iloc[-1] == pytest.approx(25)

    assert minus.iloc[-1] == pytest.approx(0)

    assert adx.iloc[-1] == pytest.approx(100)


def test_adx_flat_market():

    prices = pd.Series([100.0] * 60)

    plus, minus, dx, adx = (
        advanced_service.calculate_adx(
            prices, prices, prices
        )
    )

    assert adx.iloc[-1] == pytest.approx(0)


def test_support_resistance():

    high = pd.Series([110.0] * 21)
    low = pd.Series([90.0] * 21)

    support, resistance = (
        advanced_service
        .calculate_support_resistance(
            high, low
        )
    )

    assert support.iloc[-1] == 90

    assert resistance.iloc[-1] == 110


def test_donchian_channels():

    high = pd.Series([120.0] * 30)
    low = pd.Series([80.0] * 30)

    upper, lower, middle = (
        advanced_service
        .calculate_donchian_channels(
            high, low
        )
    )

    assert upper.iloc[-1] == 120

    assert lower.iloc[-1] == 80

    assert middle.iloc[-1] == 100


def test_breakout_detection():

    close = pd.Series([120.0, 80.0, 100.0])

    support = pd.Series([90.0] * 3)

    resistance = pd.Series([110.0] * 3)

    up, down = (
        advanced_service.calculate_breakouts(
            close, support, resistance
        )
    )

    assert up.tolist() == [1, 0, 0]

    assert down.tolist() == [0, 1, 0]


def test_no_current_candle_in_resistance():

    high = pd.Series(
        [110.0] * 20 + [150.0]
    )

    low = pd.Series(
        [90.0] * 21
    )

    support, resistance = (
        advanced_service
        .calculate_support_resistance(
            high, low
        )
    )

    assert resistance.iloc[-1] == 110


# =========================================
# COMPLETE TECHNICAL ENGINE
# =========================================

def test_complete_technical_engine(
    historical_records
):

    with patch(
        "backend.services.technical_analysis."
        "market_service.get_history",
        return_value=historical_records
    ):

        result = (
            advanced_service
            .get_technical_summary(
                "TEST", "1y"
            )
        )

    columns = (
        advanced_service.TREND_COLUMNS
        + advanced_service.MOMENTUM_COLUMNS
        + advanced_service.VOLATILITY_COLUMNS
        + advanced_service.VOLUME_COLUMNS
        + advanced_service.ADVANCED_COLUMNS
    )

    assert len(columns) == 47

    assert all(
        column in result
        for column in columns
    )

    assert result["symbol"] == "TEST"

    assert result["total_records"] == 260

    assert result["rsi_14"] == pytest.approx(100)


# =========================================
# SIGNAL GENERATION TESTS
# =========================================

@pytest.mark.parametrize(
    "score,expected",
    [
        (-100, "strong_bearish"),
        (-60, "strong_bearish"),
        (-20, "bearish"),
        (0, "neutral"),
        (20, "bullish"),
        (60, "strong_bullish"),
        (100, "strong_bullish"),
        (None, "insufficient_data")
    ]
)
def test_signal_classification(
    score, expected
):

    assert (
        signal_service.classify_signal(score)
        == expected
    )


def test_signal_missing_data():

    result = signal_service.analyze_indicators(
        {}
    )

    assert result["overall_score"] is None

    assert result["signal"] == "insufficient_data"

    assert result["data_coverage_percent"] == 0


def test_signal_weighted_score():

    values = [80, 60, 40, 50]

    categories = {
        key: {
            "score": value,
            "coverage_percent": 100
        }
        for key, value in zip(
            signal_service.WEIGHTS,
            values
        )
    }

    score, coverage = (
        signal_service.calculate_overall_score(
            categories
        )
    )

    assert score == pytest.approx(61)

    assert coverage == 100


def test_signal_high_risk():

    result = signal_service.assess_risk({
        "normalized_atr": 6,
        "historical_volatility_20": 70
    })

    assert result["risk_level"] == "very_high"


def test_signal_integration(
    historical_records
):

    with patch(
        "backend.services.technical_analysis."
        "market_service.get_history",
        return_value=historical_records
    ):

        result = signal_service.get_signal(
            "TEST"
        )

    assert result["overall_score"] is not None

    assert -100 <= result["overall_score"] <= 100

    assert result["data_coverage_percent"] == 100


# =========================================
# FUNDAMENTAL ANALYSIS TESTS
# =========================================

def test_fundamental_percentage():

    assert (
        fundamental_service.percentage(0.25)
        == pytest.approx(25)
    )


def test_debt_to_equity_conversion():

    result = (
        fundamental_service
        .extract_financial_health({
            "debtToEquity": 75
        })
    )

    assert result["debt_to_equity"] == 0.75


def test_fundamental_analysis(company_info):

    result = fundamental_service.analyze_company(
        company_info, "TEST"
    )

    assert result["fundamental_score"] == 100

    assert result["classification"] == "very_strong"

    assert result["data_coverage_percent"] == 100


def test_fundamental_missing_data():

    result = fundamental_service.analyze_company(
        {}, "TEST"
    )

    assert result["fundamental_score"] is None

    assert result["classification"] == (
        "insufficient_data"
    )


def test_fundamental_financial_sector(
    company_info
):

    company_info["sector"] = "Financial Services"

    result = fundamental_service.analyze_company(
        company_info, "TEST"
    )

    assert result["fundamental_score"] is None


def test_fundamental_cash_flow(company_info):

    result = fundamental_service.extract_cash_flow(
        company_info
    )

    assert result["fcf_yield_percent"] == (
        pytest.approx(8)
    )

    assert result["fcf_margin_percent"] == (
        pytest.approx(16)
    )


def test_fundamental_dividend(company_info):

    result = fundamental_service.extract_dividends(
        company_info
    )

    assert result["dividend_yield_percent"] == 2

    assert result["payout_ratio_percent"] == 25


# =========================================
# COMBINED INTELLIGENCE TESTS
# =========================================

def test_score_normalization():

    assert (
        intelligence_service
        .normalize_technical_score(-100)
        == 0
    )

    assert (
        intelligence_service
        .normalize_technical_score(0)
        == 50
    )

    assert (
        intelligence_service
        .normalize_technical_score(100)
        == 100
    )


def test_combined_score():

    result = (
        intelligence_service
        .calculate_combined_score(60, 75)
    )

    assert result == pytest.approx(77.25)


def test_combined_missing_score():

    assert (
        intelligence_service
        .calculate_combined_score(80, None)
        is None
    )


def test_conflict_detection():

    result = (
        intelligence_service.detect_conflict(
            80, 30
        )
    )

    assert result["conflict_detected"] is True

    assert result["score_difference"] == 60


def test_partial_report():

    result = intelligence_service.build_report(
        "TEST",
        "1y",
        technical={"overall_score": 60}
    )

    assert result["status"] == "partial"

    assert result["scores"]["combined_score"] is None


def test_complete_failure():

    result = intelligence_service.build_report(
        "TEST", "1y"
    )

    assert result["status"] == "failed"


def test_combined_integration(
    historical_records,
    company_info
):

    with patch(
        "backend.services.technical_analysis."
        "market_service.get_history",
        return_value=historical_records
    ), patch(
        "backend.services.fundamental_engine."
        "fundamental_service.fetch_company_data",
        return_value=company_info
    ):

        result = (
            intelligence_service
            .get_intelligence_report("TEST")
        )

    assert result["status"] == "complete"

    assert result["scores"]["combined_score"] is not None


def test_graceful_degradation(company_info):

    with patch(
        "backend.services.financial_intelligence."
        "signal_service.get_signal",
        side_effect=RuntimeError("Provider failed")
    ), patch(
        "backend.services.fundamental_engine."
        "fundamental_service.fetch_company_data",
        return_value=company_info
    ):

        result = (
            intelligence_service
            .get_intelligence_report("TEST")
        )

    assert result["status"] == "partial"

    assert "technical" in result["errors"]

    assert result["fundamental_analysis"] is not None


# =========================================
# REST API TESTS
# =========================================

def test_api_health():

    response = client.get(
        "/api/analysis/health"
    )

    assert response.status_code == 200

    assert response.json()["technical_features"] == 47


@pytest.mark.parametrize(
    "endpoint",
    [
        "summary",
        "trend",
        "momentum",
        "volatility",
        "volume",
        "advanced",
        "technical",
        "signal"
    ]
)
def test_analysis_endpoints(
    endpoint,
    historical_records
):

    with patch(
        "backend.services.technical_analysis."
        "market_service.get_history",
        return_value=historical_records
    ):

        response = client.get(
            f"/api/analysis/{endpoint}/TEST"
        )

    assert response.status_code == 200

    assert response.json()["symbol"] == "TEST"


def test_api_historical_indicators(
    historical_records
):

    with patch(
        "backend.services.technical_analysis."
        "market_service.get_history",
        return_value=historical_records
    ):

        response = client.get(
            "/api/analysis/indicators/TEST?limit=5"
        )

    assert response.status_code == 200

    result = response.json()

    assert result["returned_records"] == 5

    assert len(result["data"]) == 5


def test_api_nan_serialization(
    historical_records
):

    with patch(
        "backend.services.technical_analysis."
        "market_service.get_history",
        return_value=historical_records[:10]
    ):

        response = client.get(
            "/api/analysis/indicators/TEST"
        )

    assert response.status_code == 200

    assert (
        response.json()["data"][0]["sma_200"]
        is None
    )


def test_api_fundamental(company_info):

    with patch(
        "backend.services.fundamental_engine."
        "fundamental_service.fetch_company_data",
        return_value=company_info
    ):

        response = client.get(
            "/api/analysis/fundamental/TEST"
        )

    assert response.status_code == 200

    assert response.json()["fundamental_score"] == 100


def test_api_intelligence(
    historical_records,
    company_info
):

    with patch(
        "backend.services.technical_analysis."
        "market_service.get_history",
        return_value=historical_records
    ), patch(
        "backend.services.fundamental_engine."
        "fundamental_service.fetch_company_data",
        return_value=company_info
    ):

        response = client.get(
            "/api/analysis/intelligence/TEST"
        )

    assert response.status_code == 200

    assert response.json()["status"] == "complete"


def test_api_invalid_symbol():

    response = client.get(
        "/api/analysis/technical/TEST%40INVALID"
    )

    assert response.status_code == 400


def test_api_invalid_period():

    response = client.get(
        "/api/analysis/technical/TEST?period=invalid"
    )

    assert response.status_code == 422


def test_api_invalid_limit():

    response = client.get(
        "/api/analysis/indicators/TEST?limit=5000"
    )

    assert response.status_code == 422


def test_api_empty_history():

    with patch(
        "backend.services.technical_analysis."
        "market_service.get_history",
        return_value=[]
    ):

        response = client.get(
            "/api/analysis/technical/TEST"
        )

    assert response.status_code == 422


def test_api_fundamental_failure():

    with patch(
        "backend.services.fundamental_engine."
        "fundamental_service.fetch_company_data",
        side_effect=FundamentalAnalysisError(
            "Provider unavailable"
        )
    ):

        response = client.get(
            "/api/analysis/fundamental/TEST"
        )

    assert response.status_code == 502


def test_api_intelligence_failure():

    with patch(
        "backend.services.financial_intelligence."
        "signal_service.get_signal",
        side_effect=RuntimeError("Unavailable")
    ), patch(
        "backend.services.financial_intelligence."
        "fundamental_service.get_fundamental_summary",
        side_effect=RuntimeError("Unavailable")
    ):

        response = client.get(
            "/api/analysis/intelligence/TEST"
        )

    assert response.status_code == 503
