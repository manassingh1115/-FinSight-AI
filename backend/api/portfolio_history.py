from backend.security.ownership import get_owned_db, owner_id

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.database.portfolio_models import (
    Portfolio,
    PortfolioHolding
)

from backend.services.portfolio_history import (
    portfolio_history_service,
    PortfolioHistoryError
)


router = APIRouter(
    prefix="/api/portfolios",
    tags=["Portfolio History"]
)


@router.get("/{portfolio_id}/history")
def get_portfolio_history(
    portfolio_id: int,
    period: Literal[
        "1mo",
        "3mo",
        "6mo",
        "1y",
        "2y"
    ] = "1y",
    db: Session = Depends(get_owned_db)
):

    portfolio = db.query(Portfolio).filter(
        Portfolio.id == portfolio_id,
        Portfolio.owner_id == owner_id(db)
    ).first()

    if portfolio is None:

        raise HTTPException(
            status_code=404,
            detail="Portfolio not found"
        )

    holdings = db.query(
        PortfolioHolding
    ).filter(
        PortfolioHolding.portfolio_id
        == portfolio_id
    ).all()

    try:

        result = portfolio_history_service.calculate(
            holdings=holdings,
            currency=portfolio.currency,
            period=period
        )

        return {
            "portfolio_id": portfolio.id,
            "portfolio_name": portfolio.name,
            **result
        }

    except PortfolioHistoryError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc
