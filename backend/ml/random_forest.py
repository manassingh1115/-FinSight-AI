
import json
import joblib
import numpy as np

from datetime import datetime, timezone

from sklearn.ensemble import (
    RandomForestRegressor,
    RandomForestClassifier
)

from backend.ml.config import ml_config

from backend.ml.preprocessing import (
    preprocessing_service
)

from backend.ml.evaluation import (
    evaluation_service
)

from backend.ml.trainer import (
    training_service
)


class RandomForestError(Exception):
    pass


class RandomForestService:

    def __init__(self):

        self.config = ml_config
        self.config.initialize_directories()

    # =====================================
    # MODEL CONFIGURATION
    # =====================================

    @staticmethod
    def get_parameters():

        return {
            "n_estimators": 200,
            "max_depth": 10,
            "min_samples_split": 20,
            "min_samples_leaf": 10,
            "max_features": "sqrt",
            "bootstrap": True,
            "random_state": 42,
            "n_jobs": -1
        }

    def create_regressor(self):

        return RandomForestRegressor(
            **self.get_parameters()
        )

    def create_classifier(self):

        return RandomForestClassifier(
            **self.get_parameters()
        )

    # =====================================
    # FEATURE IMPORTANCE
    # =====================================

    @staticmethod
    def get_feature_importance(
        model,
        features
    ):

        importance = model.feature_importances_

        if len(importance) != len(features):

            raise RandomForestError(
                "Feature importance length mismatch"
            )

        results = [
            {
                "feature": feature,
                "importance": float(score)
            }

            for feature, score in zip(
                features,
                importance
            )
        ]

        return sorted(
            results,
            key=lambda item: item["importance"],
            reverse=True
        )

    # =====================================
    # TRAIN REGRESSION MODEL
    # =====================================

    def train_regressor(
        self,
        datasets,
        horizon
    ):

        train = datasets["train"]
        validation = datasets["validation"]

        X_train = train["X"]
        y_train = train["y_regression"]

        X_validation = validation["X"]
        y_validation = validation["y_regression"]

        model = self.create_regressor()

        print("\nTraining Random Forest Regressor...")

        model.fit(X_train, y_train)

        train_predictions = model.predict(
            X_train
        )

        validation_predictions = model.predict(
            X_validation
        )

        train_metrics = (
            evaluation_service.evaluate_regression(
                y_train,
                train_predictions
            )
        )

        validation_metrics = (
            evaluation_service.evaluate_regression(
                y_validation,
                validation_predictions
            )
        )

        importance = self.get_feature_importance(
            model,
            X_train.columns
        )

        model_path = training_service.save_model(
            model,
            "random_forest_regressor",
            "regression",
            horizon,
            X_train.columns
        )

        rmse_gap = (
            validation_metrics["rmse"]
            - train_metrics["rmse"]
        )

        print("Training RMSE:", train_metrics["rmse"])

        print(
            "Validation RMSE:",
            validation_metrics["rmse"]
        )

        print(
            "Validation R2:",
            validation_metrics["r2"]
        )

        print("Model saved successfully")

        return {
            "model_name": "random_forest_regressor",
            "task": "regression",
            "evaluation_split": "validation",
            "parameters": model.get_params(),
            "training_metrics": train_metrics,
            "metrics": validation_metrics,
            "rmse_gap": round(rmse_gap, 6),
            "feature_importance": importance,
            "model_path": model_path
        }

    # =====================================
    # TRAIN CLASSIFICATION MODEL
    # =====================================

    def train_classifier(
        self,
        datasets,
        horizon
    ):

        train = datasets["train"]
        validation = datasets["validation"]

        X_train = train["X"]
        y_train = train["y_classification"]

        X_validation = validation["X"]
        y_validation = validation["y_classification"]

        model = self.create_classifier()

        print("\nTraining Random Forest Classifier...")

        model.fit(X_train, y_train)

        class_index = list(
            model.classes_
        ).index(1)

        train_predictions = model.predict(
            X_train
        )

        train_probabilities = model.predict_proba(
            X_train
        )[:, class_index]

        validation_predictions = model.predict(
            X_validation
        )

        validation_probabilities = model.predict_proba(
            X_validation
        )[:, class_index]

        train_metrics = (
            evaluation_service.evaluate_classification(
                y_train,
                train_predictions,
                train_probabilities
            )
        )

        validation_metrics = (
            evaluation_service.evaluate_classification(
                y_validation,
                validation_predictions,
                validation_probabilities
            )
        )

        importance = self.get_feature_importance(
            model,
            X_train.columns
        )

        model_path = training_service.save_model(
            model,
            "random_forest_classifier",
            "classification",
            horizon,
            X_train.columns
        )

        accuracy_gap = (
            train_metrics["accuracy"]
            - validation_metrics["accuracy"]
        )

        print(
            "Training accuracy:",
            train_metrics["accuracy"]
        )

        print(
            "Validation accuracy:",
            validation_metrics["accuracy"]
        )

        print(
            "Validation F1:",
            validation_metrics["f1_score"]
        )

        print(
            "Validation ROC-AUC:",
            validation_metrics["roc_auc"]
        )

        print("Model saved successfully")

        return {
            "model_name": "random_forest_classifier",
            "task": "classification",
            "evaluation_split": "validation",
            "parameters": model.get_params(),
            "training_metrics": train_metrics,
            "metrics": validation_metrics,
            "accuracy_gap": round(accuracy_gap, 6),
            "feature_importance": importance,
            "model_path": model_path
        }

    # =====================================
    # COMPARE EXISTING MODELS
    # =====================================

    def compare_models(
        self,
        datasets,
        horizon,
        regression,
        classification
    ):

        validation = datasets["validation"]

        X = validation["X"]

        regression_results = {}

        classification_results = {}

        regression_names = [
            "zero_return_baseline",
            "linear_regression"
        ]

        classification_names = [
            "majority_class_baseline",
            "logistic_regression"
        ]

        for name in regression_names:

            artifact = training_service.load_model(
                name,
                horizon
            )

            if artifact["feature_columns"] != list(X.columns):

                raise RandomForestError(
                    f"{name}: feature mismatch"
                )

            predictions = artifact["model"].predict(X)

            regression_results[name] = (
                evaluation_service.evaluate_regression(
                    validation["y_regression"],
                    predictions
                )
            )

        for name in classification_names:

            artifact = training_service.load_model(
                name,
                horizon
            )

            if artifact["feature_columns"] != list(X.columns):

                raise RandomForestError(
                    f"{name}: feature mismatch"
                )

            model = artifact["model"]

            predictions = model.predict(X)

            class_index = list(
                model.classes_
            ).index(1)

            probabilities = model.predict_proba(
                X
            )[:, class_index]

            classification_results[name] = (
                evaluation_service.evaluate_classification(
                    validation["y_classification"],
                    predictions,
                    probabilities
                )
            )

        regression_results[
            "random_forest_regressor"
        ] = regression["metrics"]

        classification_results[
            "random_forest_classifier"
        ] = classification["metrics"]

        regression_ranking = sorted(
            regression_results,
            key=lambda name: (
                regression_results[name]["rmse"]
            )
        )

        classification_ranking = sorted(
            classification_results,
            key=lambda name: (
                classification_results[name]["accuracy"]
            ),
            reverse=True
        )

        return {
            "regression": regression_results,
            "classification": classification_results,
            "regression_ranking": regression_ranking,
            "classification_ranking": classification_ranking,
            "best_regression_model": regression_ranking[0],
            "best_classification_model": classification_ranking[0],
            "regression_selection_metric": "rmse",
            "classification_selection_metric": "accuracy"
        }

    # =====================================
    # SAVE TRAINING REPORT
    # =====================================

    def save_report(self, report):

        horizon = report["horizon"]

        path = (
            self.config.MODEL_DIR
            / f"random_forest_metrics_{horizon}d.json"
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
    # LOAD SAVED RANDOM FOREST MODEL
    # =====================================

    def load_model(self, name, horizon):

        allowed_models = {
            "random_forest_regressor",
            "random_forest_classifier"
        }

        if name not in allowed_models:

            raise RandomForestError(
                "Unsupported Random Forest model"
            )

        if horizon not in self.config.PREDICTION_HORIZONS:

            raise RandomForestError(
                "Unsupported prediction horizon"
            )

        path = (
            self.config.MODEL_DIR
            / f"{name}_{horizon}d.joblib"
        )

        if not path.exists():

            raise RandomForestError(
                f"Model not found: {name}"
            )

        return joblib.load(path)

    # =====================================
    # PRINT MODEL COMPARISON
    # =====================================

    @staticmethod
    def print_comparison(comparison):

        print("\nREGRESSION MODEL COMPARISON")

        print("-" * 65)

        for name in comparison["regression_ranking"]:

            metrics = comparison["regression"][name]

            print(
                f"{name:30s} "
                f"RMSE={metrics['rmse']:.4f} "
                f"MAE={metrics['mae']:.4f}"
            )

        print("\nCLASSIFICATION MODEL COMPARISON")

        print("-" * 65)

        for name in comparison["classification_ranking"]:

            metrics = comparison["classification"][name]

            print(
                f"{name:30s} "
                f"Accuracy={metrics['accuracy']:.4f} "
                f"F1={metrics['f1_score']:.4f}"
            )

    # =====================================
    # COMPLETE TRAINING PIPELINE
    # =====================================

    def train(self, horizon=None):

        if horizon is None:

            horizon = self.config.DEFAULT_HORIZON

        datasets, metadata = (
            preprocessing_service.load_datasets(
                horizon
            )
        )

        training_service.validate_training_data(
            datasets
        )

        print("\n" + "=" * 65)

        print("FINSIGHT AI - RANDOM FOREST TRAINING")

        print("=" * 65)

        print("Prediction horizon:", horizon)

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

        regression = self.train_regressor(
            datasets,
            horizon
        )

        classification = self.train_classifier(
            datasets,
            horizon
        )

        comparison = self.compare_models(
            datasets,
            horizon,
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
            "feature_count": metadata["feature_count"],
            "feature_columns": metadata["feature_columns"],
            "regression": regression,
            "classification": classification,
            "comparison": comparison
        }

        report_path = self.save_report(report)

        self.print_comparison(comparison)

        print("\nTOP 10 REGRESSION FEATURES")

        for item in regression["feature_importance"][:10]:

            print(
                f"{item['feature']:35s} "
                f"{item['importance']:.6f}"
            )

        print("\nTOP 10 CLASSIFICATION FEATURES")

        for item in classification["feature_importance"][:10]:

            print(
                f"{item['feature']:35s} "
                f"{item['importance']:.6f}"
            )

        print("\nBest regression model:")

        print(
            comparison["best_regression_model"]
        )

        print("\nBest classification model:")

        print(
            comparison["best_classification_model"]
        )

        print("\nTraining-validation RMSE gap:")

        print(regression["rmse_gap"])

        print("\nTraining-validation accuracy gap:")

        print(classification["accuracy_gap"])

        print("\nReport:", report_path)

        print("\nRANDOM FOREST TRAINING COMPLETED")

        return report


random_forest_service = RandomForestService()


if __name__ == "__main__":

    for horizon in ml_config.PREDICTION_HORIZONS:

        random_forest_service.train(horizon)

    print("\nALL RANDOM FOREST MODELS TRAINED")
