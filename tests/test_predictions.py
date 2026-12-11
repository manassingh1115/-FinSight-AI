
import json
import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.api import predictions


@pytest.fixture
def client(tmp_path, monkeypatch):

    monkeypatch.setattr(
        predictions,
        "MODEL_DIR",
        tmp_path
    )

    reports = {
        "model_registry.json": {
            "status": "completed",
            "horizons": {
                "5": {
                    "regression_model":
                        "random_forest_regressor",
                    "classification_model":
                        "logistic_regression"
                }
            }
        },

        "final_evaluation_5d.json": {
            "status": "completed",
            "horizon": 5
        },

        "walk_forward_metrics_5d.json": {
            "status": "completed",
            "horizon": 5
        },

        "portfolio_backtest_5d.json": {
            "status": "completed",
            "horizon": 5,
            "metrics": {
                "initial_capital": 100000
            }
        },

        "risk_analysis_5d.json": {
            "status": "completed",
            "horizon": 5
        },

        "shap_classification_5d.json": {
            "status": "completed",
            "task": "classification"
        },

        "shap_regression_5d.json": {
            "status": "completed",
            "task": "regression"
        }
    }

    for filename, content in reports.items():

        (tmp_path / filename).write_text(
            json.dumps(content),
            encoding="utf-8"
        )

    app = FastAPI()

    app.include_router(predictions.router)

    return TestClient(app)


# =====================================
# SERVICE STATUS
# =====================================

def test_prediction_status(client):

    response = client.get(
        "/api/predictions/status"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "online"

    assert data["model_registry_available"] is True

    assert "horizons" in data


def test_supported_horizons(client):

    response = client.get(
        "/api/predictions/status"
    )

    data = response.json()

    assert set(data["horizons"]) == {
        "1", "5", "10"
    }


def test_report_availability(client):

    data = client.get(
        "/api/predictions/status"
    ).json()

    assert data["horizons"]["5"]["evaluation"]

    assert not data["horizons"]["1"]["evaluation"]


# =====================================
# MODEL REGISTRY
# =====================================

def test_model_registry(client):

    response = client.get(
        "/api/predictions/models"
    )

    assert response.status_code == 200

    assert "horizons" in response.json()


# =====================================
# REPORT ENDPOINTS
# =====================================

@pytest.mark.parametrize(
    "endpoint",
    [
        "evaluation",
        "walk-forward",
        "backtest",
        "risk",
        "explain"
    ]
)
def test_report_endpoint(client, endpoint):

    response = client.get(
        f"/api/predictions/{endpoint}/5"
    )

    assert response.status_code == 200

    assert response.json()["status"] == "completed"


# =====================================
# SHAP EXPLAINABILITY
# =====================================

def test_classification_explanation(client):

    response = client.get(
        "/api/predictions/explain/5",
        params={"task": "classification"}
    )

    assert response.status_code == 200

    assert response.json()["task"] == (
        "classification"
    )


def test_regression_explanation(client):

    response = client.get(
        "/api/predictions/explain/5",
        params={"task": "regression"}
    )

    assert response.status_code == 200

    assert response.json()["task"] == (
        "regression"
    )


# =====================================
# INPUT VALIDATION
# =====================================

@pytest.mark.parametrize(
    "horizon",
    [0, 2, 3, 15, -1, "invalid"]
)
def test_invalid_horizon(client, horizon):

    response = client.get(
        f"/api/predictions/evaluation/{horizon}"
    )

    assert response.status_code == 422


def test_invalid_task(client):

    response = client.get(
        "/api/predictions/explain/5",
        params={"task": "invalid"}
    )

    assert response.status_code == 422


# =====================================
# ERROR HANDLING
# =====================================

def test_missing_report(client):

    response = client.get(
        "/api/predictions/evaluation/10"
    )

    assert response.status_code == 404


def test_missing_registry(client, tmp_path):

    (tmp_path / "model_registry.json").unlink()

    response = client.get(
        "/api/predictions/models"
    )

    assert response.status_code == 404


def test_corrupted_report(client, tmp_path):

    path = tmp_path / "final_evaluation_5d.json"

    path.write_text(
        "invalid json",
        encoding="utf-8"
    )

    response = client.get(
        "/api/predictions/evaluation/5"
    )

    assert response.status_code == 500


def test_live_inference_status(client):

    response = client.get(
        "/api/predictions/status"
    )

    assert response.json()[
        "live_inference_verified"
    ] is False
