
import json
import numpy as np
import tensorflow as tf

from datetime import datetime, timezone

from backend.ml.config import ml_config

from backend.ml.lstm_model import (
    lstm_model_service
)

from backend.ml.lstm_sequences import (
    lstm_sequence_service
)

from backend.ml.evaluation import (
    evaluation_service
)

from backend.ml.preprocessing import (
    preprocessing_service
)

from backend.ml.trainer import (
    training_service
)

from backend.ml.random_forest import (
    random_forest_service
)

from backend.ml.xgboost_model import (
    xgboost_service
)


class LSTMTrainingError(Exception):
    pass


class LSTMTrainingService:

    def __init__(self):

        self.config = ml_config

        self.config.initialize_directories()

        self.model_service = lstm_model_service

        self.sequence_service = lstm_sequence_service

    # =====================================
    # SAVE NEURAL NETWORK
    # =====================================

    def save_model(
        self,
        model,
        task,
        horizon,
        features
    ):

        name = f"lstm_{task}_{horizon}d"

        path = (
            self.config.MODEL_DIR
            / f"{name}.keras"
        )

        temporary_path = (
            self.config.MODEL_DIR
            / f"{name}.tmp.keras"
        )

        model.save(temporary_path)

        temporary_path.replace(path)

        metadata = {
            "model_name": f"lstm_{task}",
            "task": task,
            "horizon": horizon,

            "lookback": (
                self.model_service.LOOKBACK
            ),

            "feature_columns": list(features),

            "feature_count": len(features),

            "preprocessor_file": (
                f"preprocessor_{horizon}d.joblib"
            ),

            "classification_threshold": (
                0.5 if task == "classifier"
                else None
            ),

            "trained_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

        metadata_path = (
            self.config.MODEL_DIR
            / f"{name}_metadata.json"
        )

        self.write_json(
            metadata_path,
            metadata
        )

        return str(path)

    # =====================================
    # WRITE JSON SAFELY
    # =====================================

    @staticmethod
    def write_json(path, data):

        temporary_path = path.with_suffix(
            ".json.tmp"
        )

        with open(
            temporary_path,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                data,
                file,
                indent=4,
                allow_nan=False
            )

        temporary_path.replace(path)

    # =====================================
    # TRAINING HISTORY
    # =====================================

    @staticmethod
    def summarize_history(history):

        clean_history = {
            key: [
                float(value)
                for value in values
            ]

            for key, values in history.items()
        }

        losses = clean_history["val_loss"]

        return {
            "epochs_trained": len(losses),

            "best_epoch": int(
                np.argmin(losses)
            ) + 1,

            "best_validation_loss": float(
                min(losses)
            ),

            "history": clean_history
        }

    # =====================================
    # TRAIN LSTM REGRESSOR
    # =====================================

    def train_regressor(
        self,
        datasets,
        horizon
    ):

        train = datasets["train"]
        validation = datasets["validation"]

        print("\nTRAINING LSTM REGRESSOR")

        model, history = (
            self.model_service.train_model(
                train["X"],
                train["y_regression"],
                validation["X"],
                validation["y_regression"],
                "regression"
            )
        )

        train_predictions = (
            self.model_service.predict(
                model,
                train["X"]
            )
        )

        validation_predictions = (
            self.model_service.predict(
                model,
                validation["X"]
            )
        )

        train_metrics = (
            evaluation_service.evaluate_regression(
                train["y_regression"],
                train_predictions
            )
        )

        validation_metrics = (
            evaluation_service.evaluate_regression(
                validation["y_regression"],
                validation_predictions
            )
        )

        path = self.save_model(
            model,
            "regressor",
            horizon,
            train["feature_columns"]
        )

        return {
            "model_name": "lstm_regressor",

            "task": "regression",

            "training_metrics": train_metrics,

            "metrics": validation_metrics,

            "training_history": (
                self.summarize_history(history)
            ),

            "model_path": path
        }

    # =====================================
    # TRAIN LSTM CLASSIFIER
    # =====================================

    def train_classifier(
        self,
        datasets,
        horizon
    ):

        train = datasets["train"]
        validation = datasets["validation"]

        print("\nTRAINING LSTM CLASSIFIER")

        model, history = (
            self.model_service.train_model(
                train["X"],
                train["y_classification"],
                validation["X"],
                validation["y_classification"],
                "classification"
            )
        )

        train_probabilities = (
            self.model_service.predict(
                model,
                train["X"]
            )
        )

        validation_probabilities = (
            self.model_service.predict(
                model,
                validation["X"]
            )
        )

        train_predictions = (
            train_probabilities > 0.5
        ).astype(int)

        validation_predictions = (
            validation_probabilities > 0.5
        ).astype(int)

        train_metrics = (
            evaluation_service.evaluate_classification(
                train["y_classification"],
                train_predictions,
                train_probabilities
            )
        )

        validation_metrics = (
            evaluation_service.evaluate_classification(
                validation["y_classification"],
                validation_predictions,
                validation_probabilities
            )
        )

        path = self.save_model(
            model,
            "classifier",
            horizon,
            train["feature_columns"]
        )

        return {
            "model_name": "lstm_classifier",

            "task": "classification",

            "training_metrics": train_metrics,

            "metrics": validation_metrics,

            "training_history": (
                self.summarize_history(history)
            ),

            "model_path": path
        }

    # =====================================
    # LOAD SAVED LSTM MODEL
    # =====================================

    def load_model(self, task, horizon):

        if task not in (
            "regressor",
            "classifier"
        ):
            raise LSTMTrainingError(
                "Unsupported LSTM task"
            )

        if horizon not in (
            self.config.PREDICTION_HORIZONS
        ):
            raise LSTMTrainingError(
                "Unsupported horizon"
            )

        path = (
            self.config.MODEL_DIR
            / f"lstm_{task}_{horizon}d.keras"
        )

        if not path.exists():
            raise LSTMTrainingError(
                f"Model not found: {path}"
            )

        metadata_path = (
            self.config.MODEL_DIR
            / f"lstm_{task}_{horizon}d_metadata.json"
        )

        with open(
            metadata_path,
            encoding="utf-8"
        ) as file:

            metadata = json.load(file)

        model = tf.keras.models.load_model(
            path,
            compile=False
        )

        expected_shape = (
            metadata["lookback"],
            metadata["feature_count"]
        )

        if tuple(model.input_shape[1:]) != expected_shape:
            raise LSTMTrainingError(
                "Saved model shape mismatch"
            )

        return {
            "model": model,
            "metadata": metadata
        }

    # =====================================
    # FAIR MODEL COMPARISON
    # =====================================

    def compare_models(
        self,
        datasets,
        horizon,
        regression,
        classification
    ):

        original, _ = (
            preprocessing_service.load_datasets(
                horizon
            )
        )

        validation = datasets["validation"]

        positions = validation[
            "metadata"
        ]["row_position"].to_numpy(dtype=int)

        X = original["validation"]["X"].iloc[
            positions
        ]

        y_reg = validation["y_regression"]
        y_cls = validation["y_classification"]

        if not np.allclose(
            X.to_numpy(dtype=float),
            validation["X"][:, -1, :],
            rtol=1e-5,
            atol=1e-7
        ):
            raise LSTMTrainingError(
                "Comparison row alignment failed"
            )

        regression_models = [
            (
                "zero_return_baseline",
                training_service
            ),
            (
                "linear_regression",
                training_service
            ),
            (
                "random_forest_regressor",
                random_forest_service
            ),
            (
                "xgboost_regressor",
                xgboost_service
            )
        ]

        classification_models = [
            (
                "majority_class_baseline",
                training_service
            ),
            (
                "logistic_regression",
                training_service
            ),
            (
                "random_forest_classifier",
                random_forest_service
            ),
            (
                "xgboost_classifier",
                xgboost_service
            )
        ]

        reg_results = {}
        cls_results = {}

        for name, service in regression_models:

            artifact = service.load_model(
                name,
                horizon
            )

            if artifact["feature_columns"] != list(X.columns):
                raise LSTMTrainingError(
                    f"{name}: feature mismatch"
                )

            predictions = artifact[
                "model"
            ].predict(X)

            reg_results[name] = (
                evaluation_service.evaluate_regression(
                    y_reg,
                    predictions
                )
            )

        for name, service in classification_models:

            artifact = service.load_model(
                name,
                horizon
            )

            if artifact["feature_columns"] != list(X.columns):
                raise LSTMTrainingError(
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

            cls_results[name] = (
                evaluation_service.evaluate_classification(
                    y_cls,
                    predictions,
                    probabilities
                )
            )

        reg_results["lstm_regressor"] = (
            regression["metrics"]
        )

        cls_results["lstm_classifier"] = (
            classification["metrics"]
        )

        regression_ranking = sorted(
            reg_results,
            key=lambda name: (
                reg_results[name]["rmse"]
            )
        )

        classification_ranking = sorted(
            cls_results,
            key=lambda name: (
                cls_results[name]["accuracy"]
            ),
            reverse=True
        )

        return {
            "evaluation_split": "validation",

            "comparison_samples": len(X),

            "regression": reg_results,

            "classification": cls_results,

            "regression_ranking": regression_ranking,

            "classification_ranking": classification_ranking,

            "best_regression_model": regression_ranking[0],

            "best_classification_model": classification_ranking[0]
        }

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
            self.sequence_service.prepare(horizon)
        )

        # Verify previous model artifacts before
        # starting expensive neural network training.

        for name in [
            "zero_return_baseline",
            "linear_regression",
            "majority_class_baseline",
            "logistic_regression"
        ]:
            training_service.load_model(
                name, horizon
            )

        for name in [
            "random_forest_regressor",
            "random_forest_classifier"
        ]:
            random_forest_service.load_model(
                name, horizon
            )

        for name in [
            "xgboost_regressor",
            "xgboost_classifier"
        ]:
            xgboost_service.load_model(
                name, horizon
            )

        print("\n" + "=" * 65)

        print("FINSIGHT AI - LSTM TRAINING")

        print("=" * 65)

        print("Prediction horizon:", horizon)

        self.sequence_service.print_summary(
            datasets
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

            "lookback": (
                self.model_service.LOOKBACK
            ),

            "feature_count": len(
                datasets["train"]["feature_columns"]
            ),

            "feature_columns": (
                datasets["train"]["feature_columns"]
            ),

            "training_sequences": len(
                datasets["train"]["X"]
            ),

            "validation_sequences": len(
                datasets["validation"]["X"]
            ),

            "regression": regression,

            "classification": classification,

            "comparison": comparison
        }

        report_path = (
            self.config.MODEL_DIR
            / f"lstm_metrics_{horizon}d.json"
        )

        self.write_json(
            report_path,
            report
        )

        self.print_comparison(comparison)

        print(
            "\nBest regression model:",
            comparison["best_regression_model"]
        )

        print(
            "Best classification model:",
            comparison["best_classification_model"]
        )

        print("\nReport:", report_path)

        print("\nLSTM TRAINING COMPLETED")

        return report


lstm_training_service = LSTMTrainingService()


if __name__ == "__main__":

    for horizon in ml_config.PREDICTION_HORIZONS:

        lstm_training_service.train(horizon)

    print("\nALL SIX LSTM MODELS TRAINED")
