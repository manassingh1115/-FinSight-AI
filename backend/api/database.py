
from typing import Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    Path
)

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from backend.database.connection import (
    get_db,
    test_database_connection
)

from backend.services.storage import storage_service
from backend.services.market_data import MarketDataError


router = APIRouter(
    prefix="/api/database",
    tags=["Database Intelligence"]
)


@router.get("/health")
def database_health():

    result = test_database_connection()

    if result["status"] != "connected":
        raise HTTPException(
            status_code=503,
            detail="Database unavailable"
        )

    return result


@router.get("/stats")
def database_stats(
    db: Session = Depends(get_db)
):
    return storage_service.get_database_stats(db)


@router.get("/stocks")
def stored_stocks(
    db: Session = Depends(get_db)
):
    return storage_service.get_stored_stocks(db)


@router.post("/sync/history/{symbol}")
def sync_stock_history(
    symbol: str = Path(
        ...,
        min_length=1,
        max_length=30
    ),
    period: Literal[
        "5d", "1mo", "3mo", "6mo",
        "1y", "2y", "5y", "10y",
        "ytd", "max"
    ] = "1y",
    db: Session = Depends(get_db)
):
    try:
        return storage_service.sync_history(
            db,
            symbol,
            period
        )

    except MarketDataError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc)
        ) from exc

    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=500,
            detail="Database synchronization failed"
        ) from exc


@router.post("/sync/company/{symbol}")
def sync_company_information(
    symbol: str = Path(
        ...,
        min_length=1,
        max_length=30
    ),
    db: Session = Depends(get_db)
):
    try:
        return storage_service.sync_company(
            db,
            symbol
        )

    except MarketDataError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc)
        ) from exc

    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=500,
            detail="Company synchronization failed"
        ) from exc


@router.get("/history/{symbol}")
def stored_history(
    symbol: str = Path(
        ...,
        min_length=1,
        max_length=30
    ),
    limit: int = Query(
        365,
        ge=1,
        le=5000
    ),
    db: Session = Depends(get_db)
):
    result = storage_service.get_stored_history(
        db,
        symbol,
        limit
    )

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Stock not found in database"
        )

    return result
