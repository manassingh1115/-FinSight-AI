
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.api.portfolio import router as portfolio_router
from backend.api.market import router as market_router
from backend.api.database import router as database_router
from backend.api.watchlist import router as watchlist_router
from backend.api.analysis import router as analysis_router
from backend.api.predictions import router as prediction_router
from backend.api.market_explorer import router as explorer_router


# ==========================================
# APPLICATION CONFIGURATION
# ==========================================

app = FastAPI(
    title="FinSight AI",
    description=(
        "AI-Powered Financial Intelligence "
        "and Portfolio Analytics Platform"
    ),
    version="1.0.0"
)


# ==========================================
# CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# ==========================================
# API ROUTERS
# ==========================================

# Financial Market Data APIs
app.include_router(market_router)


# PostgreSQL Database APIs
app.include_router(database_router)


# Watchlist Management APIs
app.include_router(watchlist_router)

app.include_router(portfolio_router)
# Financial Analysis APIs
app.include_router(analysis_router)


# AI Prediction APIs
app.include_router(prediction_router)


# Market Explorer APIs
app.include_router(explorer_router)


# ==========================================
# SYSTEM ENDPOINTS
# ==========================================

@app.get("/", tags=["System"])
def home():

    return {
        "project": "FinSight AI",
        "description": (
            "AI-Powered Financial Intelligence Platform"
        ),
        "version": "1.0.0",
        "status": "Running"
    }


@app.get("/health", tags=["System"])
def health_check():

    return {
        "status": "healthy",
        "service": "FinSight AI Backend"
    }

from backend.api.portfolio_history import router as portfolio_history_router
app.include_router(portfolio_history_router)

from backend.api.risk_history import router as risk_history_router
app.include_router(risk_history_router)

from backend.api.backtest_history import router as backtest_history_router
app.include_router(backtest_history_router)

from backend.api.auth import router as auth_router
app.include_router(auth_router)

from backend.security.middleware import SecurityMiddleware
from backend.security.logging_config import configure_security_logging

configure_security_logging()
app.add_middleware(SecurityMiddleware)

from backend.api.account import router as account_router
app.include_router(account_router)
