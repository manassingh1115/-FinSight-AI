
from math import isfinite

import pandas as pd

from fastapi import APIRouter, HTTPException

from backend.ml.config import ml_config


router = APIRouter(
    prefix="/api/risk",
    tags=["Risk Analytics"]
)


def safe_number(value):

    try:
        number = float(value)
        return number if isfinite(number) else None

    except (TypeError, ValueError):
        return None


@router.get("/history/{horizon}")
def get_risk_history(horizon: int):

    if horizon not in (1, 5, 10):

        raise HTTPException(
            status_code=422,
            detail="Horizon must be 1, 5 or 10."
        )

    path = (
        ml_config.MODEL_DIR
        / f"benchmark_equity_{horizon}d.csv"
    )

    if not path.exists():

        raise HTTPException(
            status_code=404,
            detail=(
                f"Risk history for {horizon}-day "
                "horizon has not been generated."
            )
        )

    try:

        frame = pd.read_csv(path)

        required = {
            "date",
            "equity",
            "benchmark_equity"
        }

        missing = required - set(frame.columns)

        if missing:

            raise HTTPException(
                status_code=500,
                detail=f"Missing columns: {sorted(missing)}"
            )

        frame["date"] = pd.to_datetime(
            frame["date"],
            errors="coerce"
        )

        for column in [
            "equity",
            "benchmark_equity"
        ]:

            frame[column] = pd.to_numeric(
                frame[column],
                errors="coerce"
            )

        frame = (
            frame.dropna(
                subset=[
                    "date",
                    "equity",
                    "benchmark_equity"
                ]
            )
            .sort_values("date")
            .drop_duplicates("date", keep="last")
            .reset_index(drop=True)
        )

        frame = frame[
            frame["equity"].map(isfinite)
            & frame["benchmark_equity"].map(isfinite)
            & (frame["equity"] > 0)
            & (frame["benchmark_equity"] > 0)
        ].reset_index(drop=True)

        if frame.empty:

            raise HTTPException(
                status_code=404,
                detail="No valid equity history available."
            )

        strategy_initial = float(
            frame["equity"].iloc[0]
        )

        benchmark_initial = float(
            frame["benchmark_equity"].iloc[0]
        )

        frame["strategy_return_percent"] = (
            frame["equity"] / strategy_initial - 1
        ) * 100

        frame["benchmark_return_percent"] = (
            frame["benchmark_equity"]
            / benchmark_initial - 1
        ) * 100

        frame["strategy_drawdown_percent"] = (
            frame["equity"]
            / frame["equity"].cummax() - 1
        ) * 100

        frame["benchmark_drawdown_percent"] = (
            frame["benchmark_equity"]
            / frame["benchmark_equity"].cummax() - 1
        ) * 100

        records = []

        for _, row in frame.iterrows():

            records.append({

                "date": row["date"].strftime(
                    "%Y-%m-%d"
                ),

                "strategy_equity": safe_number(
                    row["equity"]
                ),

                "benchmark_equity": safe_number(
                    row["benchmark_equity"]
                ),

                "strategy_return_percent": safe_number(
                    row["strategy_return_percent"]
                ),

                "benchmark_return_percent": safe_number(
                    row["benchmark_return_percent"]
                ),

                "strategy_drawdown_percent": safe_number(
                    row["strategy_drawdown_percent"]
                ),

                "benchmark_drawdown_percent": safe_number(
                    row["benchmark_drawdown_percent"]
                )

            })

        latest = records[-1]

        return {

            "status": "complete",

            "horizon": horizon,

            "currency": "INR",

            "total_records": len(records),

            "summary": {

                "start_date": records[0]["date"],

                "end_date": latest["date"],

                "initial_strategy_equity": (
                    strategy_initial
                ),

                "initial_benchmark_equity": (
                    benchmark_initial
                ),

                "final_strategy_equity": (
                    latest["strategy_equity"]
                ),

                "final_benchmark_equity": (
                    latest["benchmark_equity"]
                ),

                "strategy_return_percent": (
                    latest["strategy_return_percent"]
                ),

                "benchmark_return_percent": (
                    latest["benchmark_return_percent"]
                ),

                "strategy_max_drawdown_percent": (
                    safe_number(
                        frame[
                            "strategy_drawdown_percent"
                        ].min()
                    )
                ),

                "benchmark_max_drawdown_percent": (
                    safe_number(
                        frame[
                            "benchmark_drawdown_percent"
                        ].min()
                    )
                )

            },

            "data": records,

            "methodology": (
                "Historical strategy and benchmark "
                "equity curves. Returns are normalized "
                "to the first recorded valuation."
            )

        }

    except HTTPException:

        raise

    except Exception as exc:

        raise HTTPException(
            status_code=500,
            detail="Unable to process risk history."
        ) from exc
