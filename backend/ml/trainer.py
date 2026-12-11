
import json
import joblib
import numpy as np
import pandas as pd

from datetime import datetime, timezone

from sklearn.dummy import (
    DummyRegressor,
    DummyClassifier
)

from sklearn.linear_model import (
    LinearRegression,
    LogisticRegression
)

from backend.ml.config import ml_config

from backend.ml.preprocessing import (
    preprocessing_service
)

from backend.ml.evaluation import (
    evaluation_service
)


class ModelTrainingError(Exception):
    pass


class ModelTrainingService:

    def __init__(self):

        self.config = ml_config

        self.config.initialize_directories()

    # =====================================
    # REGRESSION MODELS
    # =====================================

    @staticmethod
    def get_regression_models():

        return {

            "zero_return_baseline": (
                DummyRegressor(
                    strategy="constant",
                    constant=0.0
                )
            ),

            "linear_regression": (
                LinearRegression()
            )
        }

    # =====================================
    # CLASSIFICATION MODELS
    # =====================================

    @staticmethod
    def get_classification_models():

        return {

            "majority_class_baseline": (
                DummyClassifier(
                    strategy="prior"
                )
            ),

            "logistic_regression": (
                LogisticRegression(
                    C=1.0,
                    solver="lbfgs",
                    max_iter=3000,
                    random_state=42
                )
            )
        }

    # =====================================
    # VALIDATE TRAINING DATA
    # =====================================

    @staticmethod
    def validate_training_data(datasets):

        for name in ["train", "validation"]:

            dataset = datasets[name]

            X = dataset["X"]

            y_regression = (
                dataset["y_regression"]
            )

            y_classification = (
                dataset["y_classification"]
            )

            if X.empty:

                raise ModelTrainingError(
                    f"{name}: empty features"
                )

            if not (
                len(X)
                == len(y_regression)
                == len(y_classification)
            ):

                raise ModelTrainingError(
                    f"{name}: inconsistent lengths"
                )

            if not np.isfinite(
                X.to_numpy(dtype=float)
            ).all():

                raise ModelTrainingError(
                    f"{name}: invalid features"
                )

            if not np.isfinite(
                y_regression.to_numpy()
            ).all():

                raise ModelTrainingError(
                    f"{name}: invalid returns"
                )

            if not y_classification.isin(
                [0, 1]
            ).all():

                raise ModelTrainingError(
                    f"{name}: invalid classes"
                )

        if datasets["train"][
            "y_classification"
        ].nunique() != 2:

            raise ModelTrainingError(
                "Training requires both classes"
            )

        if list(
            datasets["train"]["X"].columns
        ) != list(
            datasets["validation"]["X"].columns
        ):

            raise ModelTrainingError(
                "Feature column mismatch"
            )

        return True

    # =====================================
    # SAVE TRAINED MODEL
    # =====================================

    def save_model(
        self,
        model,
        name,
        task,
        horizon,
        features
    ):

        path = (
            self.config.MODEL_DIR
            / f"{name}_{horizon}d.joblib"
        )

        artifact = {

            "model": model,

            "model_name": name,

            "task": task,

            "horizon": horizon,

            "feature_columns": list(features),

            "input_type": (
                "preprocessed_features"
            ),

            "preprocessor_file": (
                f"preprocessor_{horizon}d.joblib"
            ),

            "trained_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

        temporary_path = path.with_suffix(
            ".joblib.tmp"
        )

        joblib.dump(
            artifact,
            temporary_path
        )

        temporary_path.replace(path)

        return str(path)

    # =====================================
    # TRAIN REGRESSION MODELS
    # =====================================

    def train_regression_models(
        self,
        datasets,
        horizon
    ):

        train = datasets["train"]

        validation = datasets["validation"]

        X_train = train["X"]

        y_train = train["y_regression"]

        X_validation = validation["X"]

        y_validation = (
            validation["y_regression"]
        )

        results = {}

        for name, model in (
            self.get_regression_models().items()
        ):

            print(f"\nTraining {name}...")

            model.fit(X_train, y_train)

            predictions = model.predict(
                X_validation
            )

            metrics = (
                evaluation_service
                .evaluate_regression(
                    y_validation,
                    predictions
                )
            )

            path = self.save_model(
                model,
                name,
                "regression",
                horizon,
                X_train.columns
            )

            results[name] = {

                "model_name": name,

                "task": "regression",

                "evaluation_split": "validation",

                "metrics": metrics,

                "model_path": path
            }

            print("MAE:", metrics["mae"])

            print("RMSE:", metrics["rmse"])

            print("R2:", metrics["r2"])

            print("Model saved successfully")

        return results

    # =====================================
    # TRAIN CLASSIFICATION MODELS
    # =====================================

    def train_classification_models(
        self,
        datasets,
        horizon
    ):

        train = datasets["train"]

        validation = datasets["validation"]

        X_train = train["X"]

        y_train = train["y_classification"]

        X_validation = validation["X"]

        y_validation = (
            validation["y_classification"]
        )

        results = {}

        for name, model in (
            self.get_classification_models().items()
        ):

            print(f"\nTraining {name}...")

            model.fit(X_train, y_train)

            predictions = model.predict(
                X_validation
            )

            class_index = list(
                model.classes_
            ).index(1)

            probabilities = (
                model.predict_proba(
                    X_validation
                )[:, class_index]
            )

            metrics = (
                evaluation_service
                .evaluate_classification(
                    y_validation,
                    predictions,
                    probabilities
                )
            )

            path = self.save_model(
                model,
                name,
                "classification",
                horizon,
                X_train.columns
            )

            results[name] = {

                "model_name": name,

                "task": "classification",

                "evaluation_split": "validation",

                "metrics": metrics,

                "model_path": path
            }

            print(
                "Accuracy:",
                metrics["accuracy"]
            )

            print(
                "F1-score:",
                metrics["f1_score"]
            )

            print(
                "ROC-AUC:",
                metrics["roc_auc"]
            )

            print("Model saved successfully")

        return results

    # =====================================
    # COMPARE WITH BASELINES
    # =====================================

    @staticmethod
    def compare_baselines(
        regression,
        classification
    ):

        baseline_rmse = regression[
            "zero_return_baseline"
        ]["metrics"]["rmse"]

        linear_rmse = regression[
            "linear_regression"
        ]["metrics"]["rmse"]

        baseline_accuracy = classification[
            "majority_class_baseline"
        ]["metrics"]["accuracy"]

        logistic_accuracy = classification[
            "logistic_regression"
        ]["metrics"]["accuracy"]

        return {

            "linear_regression_beats_baseline": (
                linear_rmse < baseline_rmse
            ),

            "rmse_improvement_percent": (
                round(
                    (
                        baseline_rmse
                        - linear_rmse
                    ) / baseline_rmse * 100,
                    4
                )
                if baseline_rmse > 0
                else None
            ),

            "logistic_regression_beats_baseline": (
                logistic_accuracy
                > baseline_accuracy
            ),

            "accuracy_improvement_percentage_points": (
                round(
                    (
                        logistic_accuracy
                        - baseline_accuracy
                    ) * 100,
                    4
                )
            )
        }

    # =====================================
    # SAVE TRAINING REPORT
    # =====================================

    def save_training_report(self, report):

        horizon = report["horizon"]

        path = (
            self.config.MODEL_DIR
            / f"baseline_metrics_{horizon}d.json"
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
                report,
                file,
                indent=4,
                allow_nan=False
            )

        temporary_path.replace(path)

        return str(path)

    # =====================================
    # LOAD TRAINED MODEL
    # =====================================

    def load_model(self, name, horizon):

        allowed_models = {

            "zero_return_baseline",

            "majority_class_baseline",

            "linear_regression",

            "logistic_regression"
        }

        if name not in allowed_models:

            raise ModelTrainingError(
                "Unsupported model name"
            )

        if horizon not in (
            self.config.PREDICTION_HORIZONS
        ):

            raise ModelTrainingError(
                "Unsupported prediction horizon"
            )

        path = (
            self.config.MODEL_DIR
            / f"{name}_{horizon}d.joblib"
        )

        if not path.exists():

            raise ModelTrainingError(
                f"Model not found: {name}"
            )

        # Only load trusted local artifacts.

        return joblib.load(path)

    # =====================================
    # TRAIN ALL BASELINE MODELS
    # =====================================

    def train(self, horizon=None):

        if horizon is None:

            horizon = (
                self.config.DEFAULT_HORIZON
            )

        datasets, metadata = (
            preprocessing_service
            .load_datasets(horizon)
        )

        self.validate_training_data(
            datasets
        )

        print("\n" + "=" * 55)

        print("FINSIGHT AI - MODEL TRAINING")

        print("=" * 55)

        print(
            "Prediction horizon:",
            horizon
        )

        print(
            "Training records:",
            len(datasets["train"]["X"])
        )

        print(
            "Validation records:",
            len(datasets["validation"]["X"])
        )

        print(
            "Model features:",
            metadata["feature_count"]
        )

        regression = (
            self.train_regression_models(
                datasets,
                horizon
            )
        )

        classification = (
            self.train_classification_models(
                datasets,
                horizon
            )
        )

        comparison = self.compare_baselines(
            regression,
            classification
        )

        report = {

            "status": "completed",

            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "horizon": horizon,

            "evaluation_split": "validation",

            "return_unit": "percent",

            "training_records": len(
                datasets["train"]["X"]
            ),

            "validation_records": len(
                datasets["validation"]["X"]
            ),

            "feature_count": (
                metadata["feature_count"]
            ),

            "feature_columns": (
                metadata["feature_columns"]
            ),

            "regression": regression,

            "classification": classification,

            "baseline_comparison": comparison
        }

        report_path = (
            self.save_training_report(report)
        )

        print("\n" + "=" * 55)

        print("MODEL TRAINING COMPLETED")

        print("=" * 55)

        print(
            "Regression models:",
            len(regression)
        )

        print(
            "Classification models:",
            len(classification)
        )

        print(
            "Linear Regression beats baseline:",
            comparison[
                "linear_regression_beats_baseline"
            ]
        )

        print(
            "Logistic Regression beats baseline:",
            comparison[
                "logistic_regression_beats_baseline"
            ]
        )

        print(
            "Training report:",
            report_path
        )

        return report


training_service = ModelTrainingService()


if __name__ == "__main__":

    for horizon in ml_config.PREDICTION_HORIZONS:

        training_service.train(horizon)

    print("\nALL BASELINE MODELS TRAINED")
