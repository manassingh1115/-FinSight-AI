
import json

from pathlib import Path
from typing import Literal
from fastapi import APIRouter, HTTPException


router = APIRouter(
    prefix="/api/predictions",
    tags=["AI Predictions"]
)

MODEL_DIR = Path("ml_models")

SUPPORTED_HORIZONS = (1, 5, 10)


# =====================================
# HORIZON VALIDATION
# =====================================

def validate_horizon(horizon: int):

    if horizon not in SUPPORTED_HORIZONS:

        raise HTTPException(
            status_code=422,
            detail="Horizon must be 1, 5 or 10 days"
        )

    return horizon


# =====================================
# REPORT LOADER
# =====================================

def load_report(filename):

    path = MODEL_DIR / filename

    if not path.is_file():

        raise HTTPException(
            status_code=404,
            detail=f"Report not generated: {filename}"
        )

    try:

        return json.loads(
            path.read_text(encoding="utf-8")
        )

    except (OSError, ValueError):

        raise HTTPException(
            status_code=500,
            detail="Unable to read model report"
        )


# =====================================
# PREDICTION STATUS
# =====================================

@router.get("/status")
def prediction_status():

    horizons = {}

    for horizon in SUPPORTED_HORIZONS:

        reports = {

            "evaluation":
                f"final_evaluation_{horizon}d.json",

            "walk_forward":
                f"walk_forward_metrics_{horizon}d.json",

            "backtest":
                f"portfolio_backtest_{horizon}d.json",

            "risk_analysis":
                f"risk_analysis_{horizon}d.json",

            "shap_classification":
                f"shap_classification_{horizon}d.json",

            "shap_regression":
                f"shap_regression_{horizon}d.json"
        }

        horizons[str(horizon)] = {

            name: (MODEL_DIR / filename).is_file()

            for name, filename in reports.items()
        }

    return {

        "service": "FinSight AI",

        "status": "online",

        "model_registry_available": (
            MODEL_DIR / "model_registry.json"
        ).is_file(),

        "live_inference_verified": False,

        "horizons": horizons
    }


# =====================================
# MODEL REGISTRY
# =====================================

@router.get("/models")
def get_models():

    return load_report(
        "model_registry.json"
    )


# =====================================
# MODEL EVALUATION
# =====================================

@router.get("/evaluation/{horizon}")
def get_evaluation(horizon: int):

    validate_horizon(horizon)

    return load_report(
        f"final_evaluation_{horizon}d.json"
    )


# =====================================
# WALK-FORWARD VALIDATION
# =====================================

@router.get("/walk-forward/{horizon}")
def get_walk_forward(horizon: int):

    validate_horizon(horizon)

    return load_report(
        f"walk_forward_metrics_{horizon}d.json"
    )


# =====================================
# PORTFOLIO BACKTESTING
# =====================================

@router.get("/backtest/{horizon}")
def get_backtest(horizon: int):

    validate_horizon(horizon)

    return load_report(
        f"portfolio_backtest_{horizon}d.json"
    )


# =====================================
# RISK ANALYSIS
# =====================================

@router.get("/risk/{horizon}")
def get_risk_analysis(horizon: int):

    validate_horizon(horizon)

    return load_report(
        f"risk_analysis_{horizon}d.json"
    )


# =====================================
# SHAP EXPLAINABILITY
# =====================================

@router.get("/explain/{horizon}")
def get_explanation(

    horizon: int,

    task: Literal[
        "classification",
        "regression"
    ] = "classification"

):

    validate_horizon(horizon)

    return load_report(
        f"shap_{task}_{horizon}d.json"
    )
