
import json
from math import isfinite

import pandas as pd

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from backend.ml.config import ml_config


router = APIRouter(
    prefix="/api/backtesting",
    tags=["Strategy Backtesting"]
)


def validate_horizon(horizon: int):

    if horizon not in (1, 5, 10):

        raise HTTPException(
            status_code=422,
            detail="Horizon must be 1, 5 or 10."
        )


def safe_value(value):

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        value = value.item()

    if isinstance(value, float):
        return value if isfinite(value) else None

    return value


def serialize_frame(frame):

    return [
        {
            key: safe_value(value)
            for key, value in row.items()
        }
        for row in frame.to_dict(
            orient="records"
        )
    ]


def get_artifact(filename):

    path = ml_config.MODEL_DIR / filename

    if not path.exists():

        raise HTTPException(
            status_code=404,
            detail=f"Backtesting artifact unavailable: {filename}"
        )

    return path


def read_csv(path):

    try:

        return pd.read_csv(path)

    except pd.errors.EmptyDataError:

        return pd.DataFrame()

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail="Unable to read backtesting data."
        ) from exc


@router.get("/status")
def get_backtesting_status():

    horizons = []

    for horizon in (1, 5, 10):

        artifacts = {

            "report": (
                ml_config.MODEL_DIR
                / f"portfolio_backtest_{horizon}d.json"
            ).exists(),

            "equity": (
                ml_config.MODEL_DIR
                / f"portfolio_equity_{horizon}d.csv"
            ).exists(),

            "trades": (
                ml_config.MODEL_DIR
                / f"portfolio_trades_{horizon}d.csv"
            ).exists()

        }

        horizons.append({

            "horizon": horizon,

            "available": all(
                artifacts.values()
            ),

            "artifacts": artifacts

        })

    return {

        "status": "available",

        "horizons": horizons

    }


@router.get("/report/{horizon}")
def get_backtesting_report(horizon: int):

    validate_horizon(horizon)

    path = get_artifact(
        f"portfolio_backtest_{horizon}d.json"
    )

    try:

        with open(
            path,
            "r",
            encoding="utf-8"
        ) as file:

            return json.load(file)

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail="Unable to read backtesting report."
        ) from exc


@router.get("/equity/{horizon}")
def get_backtesting_equity(horizon: int):

    validate_horizon(horizon)

    path = get_artifact(
        f"portfolio_equity_{horizon}d.csv"
    )

    frame = read_csv(path)

    required = {
        "date",
        "equity"
    }

    if not required.issubset(frame.columns):

        raise HTTPException(
            status_code=500,
            detail="Invalid equity report structure."
        )

    frame["date"] = pd.to_datetime(
        frame["date"],
        errors="coerce"
    )

    frame["equity"] = pd.to_numeric(
        frame["equity"],
        errors="coerce"
    )

    frame = (
        frame.dropna(
            subset=["date", "equity"]
        )
        .sort_values("date")
        .drop_duplicates("date", keep="last")
        .reset_index(drop=True)
    )

    frame = frame[
        frame["equity"].map(isfinite)
        & (frame["equity"] >= 0)
    ].copy()

    if frame.empty:

        raise HTTPException(
            status_code=404,
            detail="No valid equity records."
        )

    initial_equity = float(
        frame["equity"].iloc[0]
    )

    if initial_equity <= 0:

        raise HTTPException(
            status_code=500,
            detail="Invalid initial equity."
        )

    frame["cumulative_return_percent"] = (
        frame["equity"] / initial_equity - 1
    ) * 100

    frame["drawdown_percent"] = (
        frame["equity"]
        / frame["equity"].cummax() - 1
    ) * 100

    frame["date"] = frame["date"].dt.strftime(
        "%Y-%m-%d"
    )

    return {

        "status": "complete",

        "horizon": horizon,

        "currency": "INR",

        "total_records": len(frame),

        "data": serialize_frame(frame),

        "methodology": (
            "Cumulative returns are normalized "
            "to the first recorded equity value."
        )

    }


@router.get("/trades/{horizon}")
def get_backtesting_trades(
    horizon: int,
    symbol: str | None = None,
    outcome: str = "all",
    offset: int = 0,
    limit: int = 100
):

    validate_horizon(horizon)

    if outcome not in (
        "all",
        "winning",
        "losing",
        "breakeven"
    ):

        raise HTTPException(
            status_code=422,
            detail="Invalid trade outcome filter."
        )

    if offset < 0 or not 1 <= limit <= 1000:

        raise HTTPException(
            status_code=422,
            detail="Invalid pagination parameters."
        )

    path = get_artifact(
        f"portfolio_trades_{horizon}d.csv"
    )

    frame = read_csv(path)

    if frame.empty:

        return {

            "status": "complete",

            "horizon": horizon,

            "total_trades": 0,

            "filtered_trades": 0,

            "offset": offset,

            "limit": limit,

            "data": []

        }

    required = {
        "symbol",
        "net_profit",
        "exit_date"
    }

    if not required.issubset(frame.columns):

        raise HTTPException(
            status_code=500,
            detail="Invalid trade report structure."
        )

    total_trades = len(frame)

    frame["net_profit"] = pd.to_numeric(
        frame["net_profit"],
        errors="coerce"
    )

    if symbol:

        frame = frame[
            frame["symbol"].astype(str).str.upper()
            == symbol.strip().upper()
        ]

    if outcome == "winning":

        frame = frame[
            frame["net_profit"] > 0
        ]

    elif outcome == "losing":

        frame = frame[
            frame["net_profit"] < 0
        ]

    elif outcome == "breakeven":

        frame = frame[
            frame["net_profit"] == 0
        ]

    frame = frame.sort_values(
        "exit_date",
        ascending=False
    )

    filtered_trades = len(frame)

    page = frame.iloc[
        offset:offset + limit
    ]

    return {

        "status": "complete",

        "horizon": horizon,

        "total_trades": total_trades,

        "filtered_trades": filtered_trades,

        "offset": offset,

        "limit": limit,

        "data": serialize_frame(page)

    }


@router.get("/stocks/{horizon}")
def get_stock_performance(horizon: int):

    validate_horizon(horizon)

    path = get_artifact(
        f"portfolio_trades_{horizon}d.csv"
    )

    frame = read_csv(path)

    if frame.empty:

        return {

            "horizon": horizon,

            "total_stocks": 0,

            "data": []

        }

    required = {
        "symbol",
        "net_profit",
        "return_percent"
    }

    if not required.issubset(frame.columns):

        raise HTTPException(
            status_code=500,
            detail="Invalid trade report structure."
        )

    for column in (
        "net_profit",
        "return_percent"
    ):

        frame[column] = pd.to_numeric(
            frame[column],
            errors="coerce"
        )

    frame = frame.dropna(
        subset=[
            "symbol",
            "net_profit",
            "return_percent"
        ]
    )

    results = []

    for symbol, group in frame.groupby("symbol"):

        total = len(group)

        winners = int(
            (group["net_profit"] > 0).sum()
        )

        losers = int(
            (group["net_profit"] < 0).sum()
        )

        results.append({

            "symbol": str(symbol),

            "total_trades": total,

            "winning_trades": winners,

            "losing_trades": losers,

            "breakeven_trades": (
                total - winners - losers
            ),

            "win_rate_percent": round(
                winners / total * 100,
                4
            ),

            "net_profit": round(
                float(group["net_profit"].sum()),
                2
            ),

            "average_trade_return_percent": round(
                float(group["return_percent"].mean()),
                4
            )

        })

    results.sort(
        key=lambda item: item["net_profit"],
        reverse=True
    )

    return {

        "horizon": horizon,

        "currency": "INR",

        "total_stocks": len(results),

        "data": results

    }


@router.get("/export/{horizon}")
def export_backtesting_trades(horizon: int):

    validate_horizon(horizon)

    path = get_artifact(
        f"portfolio_trades_{horizon}d.csv"
    )

    return FileResponse(

        path=path,

        media_type="text/csv",

        filename=f"finsight_trades_{horizon}d.csv"

    )
