from backend.security.ownership import get_owned_db, owner_id

from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from backend.database.connection import get_db

from backend.services.watchlist_service import (
    watchlist_service,
    WatchlistError,
    WatchlistNotFound,
    WatchlistConflict
)

from backend.services.market_data import MarketDataError


router = APIRouter(
    prefix="/api/watchlists",
    tags=["Watchlist Intelligence"]
)


class WatchlistCreate(BaseModel):

    name: str = Field(
        min_length=1,
        max_length=100
    )

    description: Optional[str] = Field(
        default=None,
        max_length=1000
    )


class WatchlistUpdate(BaseModel):

    name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    description: Optional[str] = Field(
        default=None,
        max_length=1000
    )


class StockAdd(BaseModel):

    symbol: str = Field(
        min_length=1,
        max_length=30
    )


def execute_service(function, *args):

    try:
        return function(*args)

    except WatchlistNotFound as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc

    except WatchlistConflict as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc

    except WatchlistError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except MarketDataError as exc:
        raise HTTPException(
            status_code=502,
            detail=str(exc)
        ) from exc

    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        ) from exc


@router.post("", status_code=201)
def create_watchlist(
    payload: WatchlistCreate,
    db: Session = Depends(get_owned_db)
):
    return execute_service(
        watchlist_service.create_watchlist,
        db,
        payload.name,
        payload.description
    )


@router.get("")
def get_all_watchlists(
    db: Session = Depends(get_owned_db)
):
    return execute_service(
        watchlist_service.get_all_watchlists,
        db
    )


@router.get("/{watchlist_id}")
def get_watchlist(
    watchlist_id: int,
    db: Session = Depends(get_owned_db)
):
    return execute_service(
        watchlist_service.get_watchlist,
        db,
        watchlist_id
    )


@router.patch("/{watchlist_id}")
def update_watchlist(
    watchlist_id: int,
    payload: WatchlistUpdate,
    db: Session = Depends(get_owned_db)
):
    return execute_service(
        watchlist_service.update_watchlist,
        db,
        watchlist_id,
        payload.model_dump(exclude_unset=True)
    )


@router.delete("/{watchlist_id}")
def delete_watchlist(
    watchlist_id: int,
    db: Session = Depends(get_owned_db)
):
    return execute_service(
        watchlist_service.delete_watchlist,
        db,
        watchlist_id
    )


@router.post(
    "/{watchlist_id}/stocks",
    status_code=201
)
def add_stock(
    watchlist_id: int,
    payload: StockAdd,
    db: Session = Depends(get_owned_db)
):
    return execute_service(
        watchlist_service.add_stock,
        db,
        watchlist_id,
        payload.symbol
    )


@router.delete(
    "/{watchlist_id}/stocks/{symbol}"
)
def remove_stock(
    watchlist_id: int,
    symbol: str,
    db: Session = Depends(get_owned_db)
):
    return execute_service(
        watchlist_service.remove_stock,
        db,
        watchlist_id,
        symbol
    )


@router.get(
    "/{watchlist_id}/performance"
)
def watchlist_performance(
    watchlist_id: int,
    db: Session = Depends(get_owned_db)
):
    return execute_service(
        watchlist_service.get_performance,
        db,
        watchlist_id
    )
