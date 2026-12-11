from backend.security.ownership import get_owned_db, owner_id

from datetime import date
from decimal import Decimal
from typing import Optional, Literal

from fastapi import (
    APIRouter,
    Depends,
    HTTPException
)

from pydantic import BaseModel, Field

from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from backend.database.connection import get_db

from backend.services.portfolio_service import (
    portfolio_service,
    PortfolioError,
    PortfolioNotFound,
    PortfolioConflict
)

from backend.services.market_data import MarketDataError


router = APIRouter(
    prefix="/api/portfolios",
    tags=["Portfolio Intelligence"]
)


# ==========================================
# REQUEST SCHEMAS
# ==========================================

class PortfolioCreate(BaseModel):

    name: str = Field(
        min_length=1,
        max_length=100
    )

    description: Optional[str] = Field(
        default=None,
        max_length=1000
    )

    currency: Literal["INR", "USD"] = "INR"


class PortfolioUpdate(BaseModel):

    name: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100
    )

    description: Optional[str] = Field(
        default=None,
        max_length=1000
    )

    currency: Optional[
        Literal["INR", "USD"]
    ] = None


class HoldingCreate(BaseModel):

    symbol: str = Field(
        min_length=1,
        max_length=30
    )

    quantity: Decimal = Field(
        gt=0,
        max_digits=20,
        decimal_places=6
    )

    purchase_price: Decimal = Field(
        gt=0,
        max_digits=20,
        decimal_places=6
    )

    purchase_date: date


class HoldingUpdate(BaseModel):

    symbol: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=30
    )

    quantity: Optional[Decimal] = Field(
        default=None,
        gt=0,
        max_digits=20,
        decimal_places=6
    )

    purchase_price: Optional[Decimal] = Field(
        default=None,
        gt=0,
        max_digits=20,
        decimal_places=6
    )

    purchase_date: Optional[date] = None


# ==========================================
# ERROR HANDLING
# ==========================================

def execute_service(function, *args):

    try:

        return function(*args)

    except PortfolioNotFound as exc:

        raise HTTPException(
            status_code=404,
            detail=str(exc)
        ) from exc

    except PortfolioConflict as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc

    except PortfolioError as exc:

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
            detail="Portfolio database operation failed"
        ) from exc


# ==========================================
# HEALTH ENDPOINT
# ==========================================

@router.get("/health")
def portfolio_health():

    return {
        "status": "available",
        "module": "Portfolio Intelligence",
        "supported_currencies": [
            "INR",
            "USD"
        ],
        "features": [
            "Portfolio Management",
            "Holdings Management",
            "Market Valuation",
            "Unrealized Profit and Loss",
            "Stock Allocation",
            "Sector Allocation",
            "Currency Validation"
        ]
    }


# ==========================================
# PORTFOLIO MANAGEMENT
# ==========================================

@router.post("", status_code=201)
def create_portfolio(

    payload: PortfolioCreate,

    db: Session = Depends(get_owned_db)

):

    return execute_service(

        portfolio_service.create_portfolio,

        db,

        payload.name,

        payload.description,

        payload.currency

    )


@router.get("")
def get_all_portfolios(

    db: Session = Depends(get_owned_db)

):

    return execute_service(

        portfolio_service.get_all_portfolios,

        db

    )


@router.get("/{portfolio_id}")
def get_portfolio(

    portfolio_id: int,

    db: Session = Depends(get_owned_db)

):

    return execute_service(

        portfolio_service.get_portfolio,

        db,

        portfolio_id

    )


@router.patch("/{portfolio_id}")
def update_portfolio(

    portfolio_id: int,

    payload: PortfolioUpdate,

    db: Session = Depends(get_owned_db)

):

    updates = payload.model_dump(
        exclude_unset=True
    )

    return execute_service(

        portfolio_service.update_portfolio,

        db,

        portfolio_id,

        updates

    )


@router.delete("/{portfolio_id}")
def delete_portfolio(

    portfolio_id: int,

    db: Session = Depends(get_owned_db)

):

    return execute_service(

        portfolio_service.delete_portfolio,

        db,

        portfolio_id

    )


# ==========================================
# HOLDINGS MANAGEMENT
# ==========================================

@router.get("/{portfolio_id}/holdings")
def get_holdings(

    portfolio_id: int,

    db: Session = Depends(get_owned_db)

):

    portfolio = execute_service(

        portfolio_service.get_portfolio,

        db,

        portfolio_id

    )

    return {

        "portfolio_id": portfolio_id,

        "currency": portfolio["currency"],

        "total": len(portfolio["holdings"]),

        "holdings": portfolio["holdings"]

    }


@router.post(
    "/{portfolio_id}/holdings",
    status_code=201
)
def add_holding(

    portfolio_id: int,

    payload: HoldingCreate,

    db: Session = Depends(get_owned_db)

):

    return execute_service(

        portfolio_service.add_holding,

        db,

        portfolio_id,

        payload.symbol,

        payload.quantity,

        payload.purchase_price,

        payload.purchase_date

    )


@router.patch(
    "/{portfolio_id}/holdings/{holding_id}"
)
def update_holding(

    portfolio_id: int,

    holding_id: int,

    payload: HoldingUpdate,

    db: Session = Depends(get_owned_db)

):

    updates = payload.model_dump(
        exclude_unset=True
    )

    return execute_service(

        portfolio_service.update_holding,

        db,

        portfolio_id,

        holding_id,

        updates

    )


@router.delete(
    "/{portfolio_id}/holdings/{holding_id}"
)
def remove_holding(

    portfolio_id: int,

    holding_id: int,

    db: Session = Depends(get_owned_db)

):

    return execute_service(

        portfolio_service.remove_holding,

        db,

        portfolio_id,

        holding_id

    )


# ==========================================
# PORTFOLIO ANALYTICS
# ==========================================

@router.get("/{portfolio_id}/analytics")
def get_portfolio_analytics(

    portfolio_id: int,

    db: Session = Depends(get_owned_db)

):

    return execute_service(

        portfolio_service.get_analytics,

        db,

        portfolio_id

    )


@router.get("/{portfolio_id}/allocation")
def get_portfolio_allocation(

    portfolio_id: int,

    db: Session = Depends(get_owned_db)

):

    analytics = execute_service(

        portfolio_service.get_analytics,

        db,

        portfolio_id

    )

    return {

        "portfolio_id": portfolio_id,

        "status": analytics["status"],

        "currency": analytics["summary"]["currency"],

        "stock_allocation":
            analytics["stock_allocation"],

        "sector_allocation":
            analytics["sector_allocation"],

        "allocation_basis":
            analytics["allocation_basis"],

        "unavailable":
            analytics["unavailable"]

    }


@router.get("/{portfolio_id}/performance")
def get_portfolio_performance(

    portfolio_id: int,

    db: Session = Depends(get_owned_db)

):

    analytics = execute_service(

        portfolio_service.get_analytics,

        db,

        portfolio_id

    )

    return {

        "portfolio_id": portfolio_id,

        "status": analytics["status"],

        "summary": analytics["summary"],

        "best_performer":
            analytics["best_performer"],

        "worst_performer":
            analytics["worst_performer"],

        "valuation_method":
            analytics["valuation_method"],

        "return_method":
            analytics["return_method"],

        "unavailable":
            analytics["unavailable"]

    }
