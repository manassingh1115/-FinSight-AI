
import json
import numpy as np

from datetime import datetime, timezone

from backend.ml.config import ml_config
from backend.ml.preprocessing import preprocessing_service
from backend.ml.evaluation import evaluation_service
from backend.ml.trainer import training_service
from backend.ml.random_forest import random_forest_service
from backend.ml.xgboost_model import xgboost_service
from backend.ml.lstm_sequences import lstm_sequence_service
from backend.ml.lstm_trainer import lstm_training_service


class ModelEvaluationError(Exception):
    pass


class ModelEvaluationService:

    REGRESSION_MODELS = {
        "zero_return_baseline": training_service,
        "linear_regression": training_service,
        "random_forest_regressor": random_forest_service,
        "xgboost_regressor": xgboost_service,
        "lstm_regressor": lstm_training_service
    }

    CLASSIFICATION_MODELS = {
        "majority_class_baseline": training_service,
        "logistic_regression": training_service,
        "random_forest_classifier": random_forest_service,
        "xgboost_classifier": xgboost_service,
        "lstm_classifier": lstm_training_service
    }

    def __init__(self):

        self.config = ml_config
        self.config.initialize_directories()

    # =====================================
    # VERIFY MODEL ARTIFACTS
    # =====================================

    def verify_artifacts(self, horizon):

        missing = []

        names = (
            list(self.REGRESSION_MODELS)
            + list(self.CLASSIFICATION_MODELS)
        )

        for name in names:

            extension = (
                "keras"
                if name.startswith("lstm_")
                else "joblib"
            )

            path = (
                self.config.MODEL_DIR
                / f"{name}_{horizon}d.{extension}"
            )

            if not path.exists():
                missing.append(str(path))

            if name.startswith("lstm_"):

                metadata_path = (
                    self.config.MODEL_DIR
                    / f"{name}_{horizon}d_metadata.json"
                )

                if not metadata_path.exists():
                    missing.append(str(metadata_path))

        if missing:

            raise ModelEvaluationError(
                "Missing model artifacts:\n"
                + "\n".join(missing)
            )

        return True

    # =====================================
    # ALIGN EVALUATION DATA
    # =====================================

    def prepare_split(
        self,
        original,
        sequences,
        split
    ):

        sequence_data = sequences[split]

        positions = sequence_data[
            "metadata"
        ]["row_position"].to_numpy(dtype=int)

        X = original[split]["X"].iloc[
            positions
        ].reset_index(drop=True)

        X_lstm = sequence_data["X"]

        if not np.allclose(
            X.to_numpy(dtype=float),
            X_lstm[:, -1, :],
            rtol=1e-5,
            atol=1e-7
        ):

            raise ModelEvaluationError(
                "Feature alignment failed"
            )

        y_reg = np.asarray(
            original[split]["y_regression"]
        ).reshape(-1)[positions]

        y_cls = np.asarray(
            original[split]["y_classification"]
        ).reshape(-1)[positions]

        if not np.allclose(
            y_reg,
            sequence_data["y_regression"],
            rtol=1e-5,
            atol=1e-7
        ):

            raise ModelEvaluationError(
                "Regression target alignment failed"
            )

        if not np.array_equal(
            y_cls,
            sequence_data["y_classification"]
        ):

            raise ModelEvaluationError(
                "Classification target alignment failed"
            )

        if len(X) == 0:

            raise ModelEvaluationError(
                "Empty evaluation dataset"
            )

        return {
            "X": X,
            "X_lstm": X_lstm,
            "y_regression": y_reg,
            "y_classification": y_cls,
            "metadata": sequence_data["metadata"]
        }

    # =====================================
    # LOAD MODEL
    # =====================================

    def load_model(
        self,
        name,
        horizon,
        task,
        feature_columns
    ):

        services = (
            self.REGRESSION_MODELS
            if task == "regression"
            else self.CLASSIFICATION_MODELS
        )

        if name not in services:

            raise ModelEvaluationError(
                f"Unknown model: {name}"
            )

        service = services[name]

        if name.startswith("lstm_"):

            lstm_task = (
                "regressor"
                if task == "regression"
                else "classifier"
            )

            artifact = service.load_model(
                lstm_task,
                horizon
            )

            saved_features = artifact[
                "metadata"
            ]["feature_columns"]

        else:

            artifact = service.load_model(
                name,
                horizon
            )

            saved_features = artifact[
                "feature_columns"
            ]

        if list(saved_features) != list(
            feature_columns
        ):

            raise ModelEvaluationError(
                f"{name}: feature mismatch"
            )

        return artifact["model"]

    # =====================================
    # REGRESSION EVALUATION
    # =====================================

    def evaluate_regression(
        self,
        name,
        horizon,
        dataset
    ):

        model = self.load_model(
            name,
            horizon,
            "regression",
            dataset["X"].columns
        )

        if name.startswith("lstm_"):

            predictions = model.predict(
                dataset["X_lstm"],
                verbose=0
            ).reshape(-1)

        else:

            predictions = np.asarray(
                model.predict(dataset["X"])
            ).reshape(-1)

        actual = dataset["y_regression"]

        if len(predictions) != len(actual):

            raise ModelEvaluationError(
                "Prediction length mismatch"
            )

        if not np.isfinite(predictions).all():

            raise ModelEvaluationError(
                "Invalid regression predictions"
            )

        metrics = (
            evaluation_service.evaluate_regression(
                actual,
                predictions
            )
        )

        errors = predictions - actual

        return {
            "model_name": name,
            "task": "regression",
            "samples": len(actual),
            "metrics": metrics,

            "error_analysis": {

                "mean_error": float(
                    np.mean(errors)
                ),

                "median_absolute_error": float(
                    np.median(np.abs(errors))
                ),

                "maximum_absolute_error": float(
                    np.max(np.abs(errors))
                ),

                "error_standard_deviation": float(
                    np.std(errors)
                ),

                "direction_accuracy": float(
                    np.mean(
                        (predictions > 0)
                        == (actual > 0)
                    )
                )
            }
        }

    # =====================================
    # CLASSIFICATION EVALUATION
    # =====================================

    def evaluate_classification(
        self,
        name,
        horizon,
        dataset
    ):

        model = self.load_model(
            name,
            horizon,
            "classification",
            dataset["X"].columns
        )

        if name.startswith("lstm_"):

            probabilities = model.predict(
                dataset["X_lstm"],
                verbose=0
            ).reshape(-1)

            predictions = (
                probabilities > 0.5
            ).astype(int)

        else:

            predictions = np.asarray(
                model.predict(dataset["X"])
            ).reshape(-1)

            class_index = list(
                model.classes_
            ).index(1)

            probabilities = model.predict_proba(
                dataset["X"]
            )[:, class_index]

        actual = dataset["y_classification"]

        if not (
            len(predictions)
            == len(probabilities)
            == len(actual)
        ):

            raise ModelEvaluationError(
                "Classification length mismatch"
            )

        if not np.isfinite(probabilities).all():

            raise ModelEvaluationError(
                "Invalid classification probabilities"
            )

        if not (
            (probabilities >= 0)
            & (probabilities <= 1)
        ).all():

            raise ModelEvaluationError(
                "Probability outside valid range"
            )

        metrics = (
            evaluation_service.evaluate_classification(
                actual,
                predictions,
                probabilities
            )
        )

        tp = int(np.sum(
            (actual == 1) & (predictions == 1)
        ))

        tn = int(np.sum(
            (actual == 0) & (predictions == 0)
        ))

        fp = int(np.sum(
            (actual == 0) & (predictions == 1)
        ))

        fn = int(np.sum(
            (actual == 1) & (predictions == 0)
        ))

        return {
            "model_name": name,
            "task": "classification",
            "samples": len(actual),
            "metrics": metrics,

            "confusion_matrix": {
                "true_positive": tp,
                "true_negative": tn,
                "false_positive": fp,
                "false_negative": fn
            },

            "brier_score": float(
                np.mean(
                    (probabilities - actual) ** 2
                )
            )
        }

    # =====================================
    # VALIDATION LEADERBOARDS
    # =====================================

    def evaluate_validation(
        self,
        horizon,
        dataset
    ):

        regression = []

        classification = []

        for name in self.REGRESSION_MODELS:

            print("Evaluating:", name)

            regression.append(
                self.evaluate_regression(
                    name,
                    horizon,
                    dataset
                )
            )

        for name in self.CLASSIFICATION_MODELS:

            print("Evaluating:", name)

            classification.append(
                self.evaluate_classification(
                    name,
                    horizon,
                    dataset
                )
            )

        regression.sort(
            key=lambda item: (
                item["metrics"]["rmse"]
            )
        )

        classification.sort(
            key=lambda item: (
                item["metrics"]["accuracy"]
            ),
            reverse=True
        )

        for rank, item in enumerate(
            regression, start=1
        ):

            item["rank"] = rank

        for rank, item in enumerate(
            classification, start=1
        ):

            item["rank"] = rank

        return {
            "regression": regression,
            "classification": classification
        }

    # =====================================
    # SELECT BEST MODELS
    # =====================================

    @staticmethod
    def select_models(leaderboard):

        return {
            "regression": (
                leaderboard["regression"][0]
                ["model_name"]
            ),

            "classification": (
                leaderboard["classification"][0]
                ["model_name"]
            ),

            "selection_split": "validation",

            "regression_metric": "rmse",

            "classification_metric": "accuracy"
        }

    # =====================================
    # PERFORMANCE GAP ANALYSIS
    # =====================================

    @staticmethod
    def analyze_performance_gap(
        validation,
        test
    ):

        val_rmse = validation[
            "regression"
        ][0]["metrics"]["rmse"]

        test_rmse = test[
            "regression"
        ]["metrics"]["rmse"]

        val_accuracy = validation[
            "classification"
        ][0]["metrics"]["accuracy"]

        test_accuracy = test[
            "classification"
        ]["metrics"]["accuracy"]

        rmse_change = (
            (test_rmse - val_rmse)
            / val_rmse * 100
            if val_rmse > 0
            else None
        )

        accuracy_drop = (
            val_accuracy - test_accuracy
        )

        warnings = []

        if (
            rmse_change is not None
            and rmse_change > 25
        ):

            warnings.append(
                "Regression performance degraded "
                "by more than 25 percent"
            )

        if accuracy_drop > 0.10:

            warnings.append(
                "Classification accuracy dropped "
                "by more than 10 percentage points"
            )

        return {
            "validation_rmse": val_rmse,
            "test_rmse": test_rmse,

            "rmse_change_percent": rmse_change,

            "validation_accuracy": val_accuracy,
            "test_accuracy": test_accuracy,

            "accuracy_drop_percentage_points": (
                accuracy_drop * 100
            ),

            "warnings": warnings
        }

    # =====================================
    # JSON SERIALIZATION
    # =====================================

    @classmethod
    def json_safe(cls, value):

        if isinstance(value, dict):

            return {
                str(k): cls.json_safe(v)
                for k, v in value.items()
            }

        if isinstance(value, (list, tuple)):

            return [
                cls.json_safe(v)
                for v in value
            ]

        if isinstance(value, np.ndarray):

            return cls.json_safe(
                value.tolist()
            )

        if isinstance(value, np.generic):

            return cls.json_safe(
                value.item()
            )

        if isinstance(value, float):

            return (
                value
                if np.isfinite(value)
                else None
            )

        return value

    def save_json(self, filename, data):

        path = (
            self.config.MODEL_DIR
            / filename
        )

        temporary_path = path.with_suffix(
            ".json.tmp"
        )

        with open(
            temporary_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                self.json_safe(data),
                file,
                indent=4,
                allow_nan=False
            )

        temporary_path.replace(path)

        return str(path)

    # =====================================
    # DISPLAY LEADERBOARD
    # =====================================

    @staticmethod
    def print_leaderboard(leaderboard):

        print("\nREGRESSION LEADERBOARD")

        print("-" * 75)

        for item in leaderboard["regression"]:

            metrics = item["metrics"]

            print(
                f"{item['rank']:2d}. "
                f"{item['model_name']:28s} "
                f"RMSE={metrics['rmse']:.4f} "
                f"MAE={metrics['mae']:.4f}"
            )

        print("\nCLASSIFICATION LEADERBOARD")

        print("-" * 75)

        for item in leaderboard["classification"]:

            metrics = item["metrics"]

            print(
                f"{item['rank']:2d}. "
                f"{item['model_name']:28s} "
                f"Accuracy={metrics['accuracy']:.4f} "
                f"F1={metrics['f1_score']:.4f}"
            )

    # =====================================
    # COMPLETE HORIZON EVALUATION
    # =====================================

    def evaluate(self, horizon=5):

        if horizon not in (
            self.config.PREDICTION_HORIZONS
        ):

            raise ModelEvaluationError(
                "Unsupported prediction horizon"
            )

        self.verify_artifacts(horizon)

        print("\n" + "=" * 70)

        print("FINSIGHT AI - FINAL MODEL EVALUATION")

        print("Prediction horizon:", horizon)

        print("=" * 70)

        original, _ = (
            preprocessing_service.load_datasets(
                horizon
            )
        )

        sequences, _ = (
            lstm_sequence_service.prepare(
                horizon,
                include_test=True
            )
        )

        validation_data = self.prepare_split(
            original,
            sequences,
            "validation"
        )

        print(
            "Validation samples:",
            len(validation_data["X"])
        )

        leaderboard = self.evaluate_validation(
            horizon,
            validation_data
        )

        selected = self.select_models(
            leaderboard
        )

        self.print_leaderboard(
            leaderboard
        )

        # Model selection is completed before
        # evaluating held-out test performance.

        test_data = self.prepare_split(
            original,
            sequences,
            "test"
        )

        print(
            "\nTest samples:",
            len(test_data["X"])
        )

        test_results = {

            "regression": self.evaluate_regression(
                selected["regression"],
                horizon,
                test_data
            ),

            "classification": (
                self.evaluate_classification(
                    selected["classification"],
                    horizon,
                    test_data
                )
            )
        }

        # Evaluate baselines on identical test
        # rows to measure genuine improvement.

        baseline_results = {

            "regression": self.evaluate_regression(
                "zero_return_baseline",
                horizon,
                test_data
            ),

            "classification": (
                self.evaluate_classification(
                    "majority_class_baseline",
                    horizon,
                    test_data
                )
            )
        }

        performance_gap = (
            self.analyze_performance_gap(
                leaderboard,
                test_results
            )
        )

        report = {
            "status": "completed",

            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "horizon": horizon,

            "validation_samples": len(
                validation_data["X"]
            ),

            "test_samples": len(
                test_data["X"]
            ),

            "feature_count": (
                validation_data["X"].shape[1]
            ),

            "validation_leaderboard": leaderboard,

            "selected_models": selected,

            "test_results": test_results,

            "test_baselines": baseline_results,

            "performance_gap": performance_gap
        }

        path = self.save_json(
            f"final_evaluation_{horizon}d.json",
            report
        )

        print("\nSELECTED REGRESSION MODEL:")

        print(selected["regression"])

        print("\nSELECTED CLASSIFICATION MODEL:")

        print(selected["classification"])

        print("\nHELD-OUT TEST RESULTS")

        print(json.dumps(
            self.json_safe(test_results),
            indent=4
        ))

        print("\nPERFORMANCE GAP")

        print(json.dumps(
            self.json_safe(performance_gap),
            indent=4
        ))

        print("\nReport saved:", path)

        print("\nMODEL EVALUATION COMPLETED")

        return report

    # =====================================
    # GENERATE MODEL REGISTRY
    # =====================================

    def evaluate_all(self):

        registry = {
            "status": "completed",

            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "selection_method": "validation_only",

            "horizons": {}
        }

        for horizon in (
            self.config.PREDICTION_HORIZONS
        ):

            report = self.evaluate(horizon)

            selected = report["selected_models"]

            registry["horizons"][str(horizon)] = {

                "regression_model": (
                    selected["regression"]
                ),

                "classification_model": (
                    selected["classification"]
                ),

                "regression_test_metrics": (
                    report["test_results"]
                    ["regression"]["metrics"]
                ),

                "classification_test_metrics": (
                    report["test_results"]
                    ["classification"]["metrics"]
                ),

                "evaluation_report": (
                    f"final_evaluation_{horizon}d.json"
                ),

                "warnings": (
                    report["performance_gap"]
                    ["warnings"]
                )
            }

        path = self.save_json(
            "model_registry.json",
            registry
        )

        print("\nMODEL REGISTRY GENERATED")

        print(json.dumps(
            self.json_safe(registry),
            indent=4
        ))

        print("\nRegistry saved:", path)

        print("\nALL MODEL EVALUATIONS COMPLETED")

        return registry


model_evaluation_service = ModelEvaluationService()


if __name__ == "__main__":

    model_evaluation_service.evaluate_all()
