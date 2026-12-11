
import logging
import re

from typing import Literal

import numpy as np
import pandas as pd

from fastapi import APIRouter, HTTPException, Query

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


logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/api/analysis",
    tags=["Financial Analysis"]
)


Period = Literal[
    "1mo",
    "3mo",
    "6mo",
    "1y",
    "2y",
    "5y",
    "10y",
    "ytd",
    "max"
]


# =========================================
# SYMBOL VALIDATION
# =========================================

def validate_symbol(symbol):

    symbol = symbol.strip().upper()

    if not symbol or len(symbol) > 30:

        raise HTTPException(
            status_code=400,
            detail="Invalid stock symbol"
        )

    if not re.fullmatch(
        r"[A-Z0-9.^=_-]+",
        symbol
    ):

        raise HTTPException(
            status_code=400,
            detail="Invalid symbol format"
        )

    return symbol


# =========================================
# SERVICE ERROR HANDLING
# =========================================

def execute_service(
    service_function,
    symbol,
    *args
):

    symbol = validate_symbol(symbol)

    try:

        return service_function(
            symbol,
            *args
        )

    except HTTPException:
        raise

    except TechnicalAnalysisError:

        raise HTTPException(
            status_code=422,
            detail=(
                "Insufficient or invalid "
                "historical market data"
            )
        )

    except FundamentalAnalysisError:

        raise HTTPException(
            status_code=502,
            detail=(
                "Fundamental data unavailable "
                "from external provider"
            )
        )

    except Exception:

        logger.exception(
            "Analysis failed for %s",
            symbol
        )

        raise HTTPException(
            status_code=500,
            detail="Financial analysis failed"
        )


# =========================================
# HEALTH CHECK
# =========================================

@router.get("/health")
def analysis_health():

    return {
        "status": "healthy",
        "service": "Financial Analysis API",
        "technical_features": len(
            advanced_service.TREND_COLUMNS
            + advanced_service.MOMENTUM_COLUMNS
            + advanced_service.VOLATILITY_COLUMNS
            + advanced_service.VOLUME_COLUMNS
            + advanced_service.ADVANCED_COLUMNS
        ),
        "services": {
            "technical_analysis": "loaded",
            "volume_analysis": "loaded",
            "advanced_analysis": "loaded",
            "signal_analysis": "loaded",
            "fundamental_analysis": "loaded",
            "financial_intelligence": "loaded"
        }
    }


# =========================================
# HISTORICAL DATA SUMMARY
# =========================================

@router.get("/summary/{symbol}")
def get_data_summary(
    symbol: str,
    period: Period = "1y"
):

    return execute_service(
        technical_service.get_data_summary,
        symbol,
        period
    )


# =========================================
# TREND ANALYSIS
# =========================================

@router.get("/trend/{symbol}")
def get_trend_analysis(
    symbol: str,
    period: Period = "1y"
):

    return execute_service(
        technical_service.get_trend_summary,
        symbol,
        period
    )


# =========================================
# MOMENTUM ANALYSIS
# =========================================

@router.get("/momentum/{symbol}")
def get_momentum_analysis(
    symbol: str,
    period: Period = "1y"
):

    return execute_service(
        technical_service.get_momentum_summary,
        symbol,
        period
    )


# =========================================
# VOLATILITY ANALYSIS
# =========================================

@router.get("/volatility/{symbol}")
def get_volatility_analysis(
    symbol: str,
    period: Period = "1y"
):

    return execute_service(
        technical_service.get_volatility_summary,
        symbol,
        period
    )


# =========================================
# VOLUME ANALYSIS
# =========================================

@router.get("/volume/{symbol}")
def get_volume_analysis(
    symbol: str,
    period: Period = "1y"
):

    return execute_service(
        volume_service.get_volume_summary,
        symbol,
        period
    )


# =========================================
# ADVANCED TREND ANALYSIS
# =========================================

@router.get("/advanced/{symbol}")
def get_advanced_analysis(
    symbol: str,
    period: Period = "1y"
):

    return execute_service(
        advanced_service.get_advanced_summary,
        symbol,
        period
    )


# =========================================
# COMPLETE TECHNICAL ANALYSIS
# =========================================

@router.get("/technical/{symbol}")
def get_technical_analysis(
    symbol: str,
    period: Period = "1y"
):

    return execute_service(
        advanced_service.get_technical_summary,
        symbol,
        period
    )


# =========================================
# HISTORICAL INDICATOR DATA
# =========================================

@router.get("/indicators/{symbol}")
def get_historical_indicators(
    symbol: str,
    period: Period = "1y",
    limit: int = Query(
        default=100,
        ge=1,
        le=1000
    )
):

    symbol = validate_symbol(symbol)

    df = execute_service(
        advanced_service.get_technical_dataframe,
        symbol,
        period
    )

    total_records = len(df)

    df = df.tail(limit).copy()

    df["date"] = pd.to_datetime(
        df["date"]
    ).dt.strftime("%Y-%m-%d")

    # JSON does not support NaN or Infinity.
    df = df.replace(
        [np.inf, -np.inf],
        np.nan
    )

    df = df.astype(object).where(
        pd.notna(df),
        None
    )

    records = df.to_dict(
        orient="records"
    )

    return {
        "symbol": symbol,
        "period": period,
        "total_records": total_records,
        "returned_records": len(records),
        "data": records
    }


# =========================================
# SIGNAL GENERATION
# =========================================

@router.get("/signal/{symbol}")
def get_signal_analysis(
    symbol: str,
    period: Period = "1y"
):

    return execute_service(
        signal_service.get_signal,
        symbol,
        period
    )


# =========================================
# FUNDAMENTAL ANALYSIS
# =========================================

@router.get("/fundamental/{symbol}")
def get_fundamental_analysis(
    symbol: str
):

    return execute_service(
        fundamental_service.get_fundamental_summary,
        symbol
    )


# =========================================
# COMBINED FINANCIAL INTELLIGENCE
# =========================================

@router.get("/intelligence/{symbol}")
def get_financial_intelligence(
    symbol: str,
    period: Period = "1y"
):

    result = execute_service(
        intelligence_service.get_intelligence_report,
        symbol,
        period
    )

    if result.get("status") == "failed":

        raise HTTPException(
            status_code=503,
            detail={
                "message": (
                    "Financial intelligence "
                    "services unavailable"
                ),
                "report": result
            }
        )

    return result
