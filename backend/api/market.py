
from typing import Literal

from fastapi import APIRouter, HTTPException, Query, Path

from backend.services.market_data import (
    market_service,
    MarketDataError
)


router = APIRouter(
    prefix="/api/market",
    tags=["Market Intelligence"]
)


@router.get("/overview")
def market_overview():
    return market_service.get_market_overview()


@router.get("/search")
def search_stocks(
    q: str = Query(..., min_length=1, max_length=100)
):
    try:
        return market_service.search_stocks(q)

    except MarketDataError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc)
        ) from exc


@router.get("/quote/{symbol}")
def get_stock_quote(
    symbol: str = Path(
        ...,
        min_length=1,
        max_length=30
    )
):
    try:
        return market_service.get_quote(symbol)

    except MarketDataError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc)
        ) from exc


@router.get("/history/{symbol}")
def get_stock_history(
    symbol: str = Path(
        ...,
        min_length=1,
        max_length=30
    ),
    period: Literal[
        "5d", "1mo", "3mo", "6mo",
        "1y", "2y", "5y", "10y",
        "ytd", "max"
    ] = "1y"
):
    try:
        return market_service.get_history(
            symbol,
            period
        )

    except MarketDataError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc)
        ) from exc


@router.get("/company/{symbol}")
def get_company_information(
    symbol: str = Path(
        ...,
        min_length=1,
        max_length=30
    )
):
    try:
        return market_service.get_company_info(symbol)

    except MarketDataError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc)
        ) from exc
