
import math
import re
import yfinance as yf

from typing import Literal
from fastapi import APIRouter, HTTPException


router = APIRouter(
    prefix="/api/explorer",
    tags=["Market Explorer"]
)


Period = Literal[
    "1mo", "3mo", "6mo", "1y", "2y", "5y"
]


def validate_symbol(symbol):

    symbol = symbol.strip().upper()

    if not re.fullmatch(
        r"[A-Z0-9.^=_-]{1,25}", symbol
    ):
        raise HTTPException(
            status_code=422,
            detail="Invalid stock symbol"
        )

    return symbol


def safe_number(value):

    try:
        value = float(value)

        return value if math.isfinite(value) else None

    except (ValueError, TypeError):
        return None


@router.get("/history/{symbol}")
def get_stock_history(
    symbol: str,
    period: Period = "6mo"
):

    symbol = validate_symbol(symbol)

    try:

        ticker = yf.Ticker(symbol)

        history = ticker.history(
            period=period,
            interval="1d",
            auto_adjust=True
        )

    except Exception as error:

        raise HTTPException(
            status_code=502,
            detail="Market data provider unavailable"
        ) from error

    if history.empty:

        raise HTTPException(
            status_code=404,
            detail=f"No market data found for {symbol}"
        )

    candles = []

    for date, row in history.iterrows():

        candle = {
            "time": date.strftime("%Y-%m-%d"),
            "open": safe_number(row["Open"]),
            "high": safe_number(row["High"]),
            "low": safe_number(row["Low"]),
            "close": safe_number(row["Close"]),
            "volume": safe_number(row["Volume"])
        }

        if any(
            candle[key] is None
            for key in ("open", "high", "low", "close")
        ):
            continue

        candles.append(candle)

    if not candles:

        raise HTTPException(
            status_code=404,
            detail="No valid historical prices found"
        )

    latest = candles[-1]

    previous = (
        candles[-2]["close"]
        if len(candles) > 1
        else None
    )

    change = (
        latest["close"] - previous
        if previous is not None
        else None
    )

    change_percent = (
        change / previous * 100
        if previous and change is not None
        else None
    )

    try:
        currency = ticker.fast_info.currency
    except Exception:
        currency = None

    return {
        "symbol": symbol,
        "period": period,
        "currency": currency,
        "price": latest["close"],
        "previous_close": previous,
        "change": change,
        "change_percent": change_percent,
        "open": latest["open"],
        "high": latest["high"],
        "low": latest["low"],
        "volume": latest["volume"],
        "last_updated": latest["time"],
        "price_type": "adjusted_daily_price",
        "source": "Yahoo Finance",
        "records": len(candles),
        "data": candles
    }
