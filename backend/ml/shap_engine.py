
import json
import numpy as np
import pandas as pd
import shap

from pathlib import Path
from datetime import datetime, timezone

from backend.ml.preprocessing import preprocessing_service
from backend.ml.model_evaluation import model_evaluation_service
from backend.ml.lstm_sequences import lstm_sequence_service


class SHAPEngineError(Exception):
    pass


class SHAPEngine:

    MODEL_DIR = Path("ml_models")

    BACKGROUND_SAMPLES = 30
    EXPLANATION_SAMPLES = 30
    TOP_FEATURES = 15
    RANDOM_STATE = 42

    # =====================================
    # LOAD MODEL REGISTRY
    # =====================================

    def load_registry(self):

        path = self.MODEL_DIR / "model_registry.json"

        if not path.exists():

            raise SHAPEngineError(
                "Model registry missing. Run "
                "backend.ml.model_evaluation first."
            )

        return json.loads(
            path.read_text(encoding="utf-8")
        )

    def get_selected_model(self, horizon, task):

        registry = self.load_registry()

        key = str(horizon)

        if key not in registry["horizons"]:

            raise SHAPEngineError(
                f"Unsupported horizon: {horizon}"
            )

        return registry["horizons"][key][
            f"{task}_model"
        ]

    # =====================================
    # SAMPLE DATA
    # =====================================

    def sample_positions(self, size, limit):

        if size == 0:

            raise SHAPEngineError(
                "Empty explanation dataset"
            )

        rng = np.random.default_rng(
            self.RANDOM_STATE
        )

        return np.sort(
            rng.choice(
                size,
                size=min(size, limit),
                replace=False
            )
        )

    # =====================================
    # MODEL PREDICTION FUNCTION
    # =====================================

    def build_predict_function(
        self,
        model,
        task,
        model_name,
        feature_columns,
        sequence_shape=None
    ):

        def predict(values):

            values = np.asarray(values)

            if model_name.startswith("lstm_"):

                values = values.reshape(
                    (-1, *sequence_shape)
                )

                return np.asarray(
                    model.predict(
                        values,
                        verbose=0
                    )
                ).reshape(-1)

            frame = pd.DataFrame(
                values,
                columns=feature_columns
            )

            if task == "classification":

                probabilities = model.predict_proba(
                    frame
                )

                index = list(
                    model.classes_
                ).index(1)

                return probabilities[:, index]

            return np.asarray(
                model.predict(frame)
            ).reshape(-1)

        return predict

    # =====================================
    # PREPARE EXPLANATION DATA
    # =====================================

    def prepare_data(
        self,
        horizon,
        model_name
    ):

        datasets, _ = (
            preprocessing_service.load_datasets(
                horizon
            )
        )

        feature_columns = list(
            datasets["train"]["X"].columns
        )

        if model_name.startswith("lstm_"):

            sequences, _ = (
                lstm_sequence_service.prepare(
                    horizon,
                    include_test=True
                )
            )

            train = np.asarray(
                sequences["train"]["X"]
            )

            test = np.asarray(
                sequences["test"]["X"]
            )

            sequence_shape = train.shape[1:]

            if sequence_shape[-1] != len(
                feature_columns
            ):

                raise SHAPEngineError(
                    "LSTM feature count mismatch"
                )

            return {

                "train": train,

                "test": test,

                "metadata": sequences["test"][
                    "metadata"
                ],

                "feature_columns": feature_columns,

                "sequence_shape": sequence_shape
            }

        return {

            "train": datasets["train"]["X"],

            "test": datasets["test"]["X"],

            "metadata": datasets["test"][
                "metadata"
            ],

            "feature_columns": feature_columns,

            "sequence_shape": None
        }

    # =====================================
    # TABULAR SHAP EXPLANATIONS
    # =====================================

    def explain_tabular(
        self,
        predict,
        background,
        samples,
        feature_columns
    ):

        masker = shap.maskers.Independent(
            background,
            max_samples=len(background)
        )

        explainer = shap.Explainer(

            predict,

            masker,

            algorithm="permutation",

            feature_names=feature_columns,

            seed=self.RANDOM_STATE
        )

        explanation = explainer(

            samples,

            max_evals=(
                2 * len(feature_columns) + 1
            )
        )

        return (

            np.asarray(explanation.values),

            np.asarray(explanation.base_values)
        )

    # =====================================
    # LSTM FEATURE GROUP EXPLANATIONS
    # =====================================

    def explain_lstm(
        self,
        predict,
        background,
        samples
    ):

        # Explain each feature across the entire
        # sequence as one group.
        #
        # Missing feature groups are replaced
        # using training background sequences.

        feature_count = samples.shape[-1]

        rng = np.random.default_rng(
            self.RANDOM_STATE
        )

        values = []

        base_values = []

        background = background[:10]

        base = float(
            np.mean(predict(background))
        )

        for index, sample in enumerate(samples):

            contributions = np.zeros(
                feature_count,
                dtype=float
            )

            permutations = 8

            for _ in range(permutations):

                order = rng.permutation(
                    feature_count
                )

                states = [background.copy()]

                current = background.copy()

                for feature in order:

                    current[:, :, feature] = (
                        sample[:, feature]
                    )

                    states.append(current.copy())

                stacked = np.concatenate(
                    states,
                    axis=0
                )

                outputs = predict(stacked)

                means = outputs.reshape(
                    feature_count + 1,
                    len(background)
                ).mean(axis=1)

                differences = np.diff(means)

                contributions[order] += differences

            contributions /= permutations

            values.append(contributions)

            base_values.append(base)

            print(
                f"LSTM explanation "
                f"{index + 1}/{len(samples)}"
            )

        return (

            np.asarray(values),

            np.asarray(base_values)
        )

    # =====================================
    # GLOBAL FEATURE IMPORTANCE
    # =====================================

    def global_importance(
        self,
        shap_values,
        feature_columns
    ):

        importance = np.mean(
            np.abs(shap_values),
            axis=0
        )

        signed_mean = np.mean(
            shap_values,
            axis=0
        )

        total = float(importance.sum())

        results = []

        for index, feature in enumerate(
            feature_columns
        ):

            results.append({

                "feature": feature,

                "mean_absolute_shap": float(
                    importance[index]
                ),

                "mean_signed_shap": float(
                    signed_mean[index]
                ),

                "importance_percent": (

                    float(
                        importance[index]
                        / total * 100
                    )

                    if total > 0
                    else 0.0
                )
            })

        results.sort(

            key=lambda item: (
                item["mean_absolute_shap"]
            ),

            reverse=True
        )

        for rank, item in enumerate(
            results,
            start=1
        ):

            item["rank"] = rank

        return results

    # =====================================
    # INDIVIDUAL PREDICTION EXPLANATION
    # =====================================

    def explain_individual(
        self,
        values,
        base_value,
        prediction,
        feature_columns,
        feature_values,
        task
    ):

        contributors = []

        for index, feature in enumerate(
            feature_columns
        ):

            contribution = float(values[index])

            contributors.append({

                "feature": feature,

                "feature_value": float(
                    feature_values[index]
                ),

                "shap_value": contribution,

                "effect": (

                    "positive"
                    if contribution > 0

                    else "negative"
                    if contribution < 0

                    else "neutral"
                )
            })

        contributors.sort(

            key=lambda item: abs(
                item["shap_value"]
            ),

            reverse=True
        )

        positive = [

            item for item in contributors

            if item["shap_value"] > 0
        ][:5]

        negative = [

            item for item in contributors

            if item["shap_value"] < 0
        ][:5]

        reconstructed = float(
            base_value + np.sum(values)
        )

        error = abs(
            reconstructed - prediction
        )

        output_name = (

            "upward_probability"

            if task == "classification"

            else "predicted_return"
        )

        return {

            "output_type": output_name,

            "base_value": float(base_value),

            "prediction": float(prediction),

            "total_contribution": float(
                np.sum(values)
            ),

            "reconstructed_prediction": reconstructed,

            "additivity_error": float(error),

            "positive_contributors": positive,

            "negative_contributors": negative,

            "top_contributors": contributors[
                :self.TOP_FEATURES
            ],

            "remaining_contribution": float(
                sum(
                    item["shap_value"]
                    for item in contributors[
                        self.TOP_FEATURES:
                    ]
                )
            ),

            "reasoning": self.generate_reasoning(
                positive,
                negative,
                output_name
            )
        }

    # =====================================
    # HUMAN-READABLE REASONING
    # =====================================

    @staticmethod
    def generate_reasoning(
        positive,
        negative,
        output_name
    ):

        messages = []

        name = output_name.replace("_", " ")

        if positive:

            features = ", ".join(

                item["feature"]

                for item in positive[:3]
            )

            messages.append(

                f"{features} contributed positively "
                f"to the model's {name}."
            )

        if negative:

            features = ", ".join(

                item["feature"]

                for item in negative[:3]
            )

            messages.append(

                f"{features} contributed negatively "
                f"to the model's {name}."
            )

        if not messages:

            messages.append(
                "No meaningful feature contributions "
                "were identified for this sample."
            )

        messages.append(

            "These explanations describe model "
            "behavior, not causal relationships "
            "or guaranteed future performance."
        )

        return " ".join(messages)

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

        if isinstance(value, pd.Timestamp):

            return value.isoformat()

        if isinstance(value, float):

            return (

                value

                if np.isfinite(value)

                else None
            )

        return value

    # =====================================
    # COMPLETE EXPLAINABILITY PIPELINE
    # =====================================

    def run(
        self,
        horizon=5,
        task="classification",
        model_name=None
    ):

        if horizon not in (1, 5, 10):

            raise SHAPEngineError(
                "Invalid prediction horizon"
            )

        if task not in (
            "classification",
            "regression"
        ):

            raise SHAPEngineError(
                "Invalid model task"
            )

        if model_name is None:

            model_name = self.get_selected_model(
                horizon,
                task
            )

        print("\nFINSIGHT AI - SHAP ENGINE")

        print("Model:", model_name)

        print("Horizon:", horizon)

        print("Task:", task)

        data = self.prepare_data(
            horizon,
            model_name
        )

        features = data["feature_columns"]

        model = model_evaluation_service.load_model(

            model_name,

            horizon,

            task,

            features
        )

        is_lstm = model_name.startswith("lstm_")

        predict = self.build_predict_function(

            model,

            task,

            model_name,

            features,

            data["sequence_shape"]
        )

        train_positions = self.sample_positions(

            len(data["train"]),

            self.BACKGROUND_SAMPLES
        )

        test_positions = self.sample_positions(

            len(data["test"]),

            5 if is_lstm

            else self.EXPLANATION_SAMPLES
        )

        if is_lstm:

            background = data["train"][
                train_positions
            ]

            samples = data["test"][
                test_positions
            ]

            shap_values, base_values = (
                self.explain_lstm(
                    predict,
                    background,
                    samples
                )
            )

            method = "grouped_permutation_shapley"

        else:

            background = data["train"].iloc[
                train_positions
            ]

            samples = data["test"].iloc[
                test_positions
            ]

            shap_values, base_values = (
                self.explain_tabular(

                    predict,

                    background,

                    samples,

                    features
                )
            )

            method = "permutation_shap"

        predictions = predict(samples)

        base_values = np.asarray(
            base_values
        ).reshape(-1)

        if shap_values.shape != (
            len(samples),
            len(features)
        ):

            raise SHAPEngineError(
                "Unexpected SHAP output shape"
            )

        if not np.isfinite(shap_values).all():

            raise SHAPEngineError(
                "Non-finite SHAP contributions"
            )

        if not np.allclose(

            base_values + shap_values.sum(axis=1),

            predictions,

            atol=1e-4,

            rtol=1e-4
        ):

            raise SHAPEngineError(
                "SHAP additivity validation failed"
            )

        importance = self.global_importance(

            shap_values,

            features
        )

        individual = []

        metadata = pd.DataFrame(
            data["metadata"]
        ).reset_index(drop=True)

        if len(metadata) != len(data["test"]):

            raise SHAPEngineError(
                "Metadata alignment failed"
            )

        for index, position in enumerate(
            test_positions
        ):

            feature_values = (

                samples[index, -1, :]

                if is_lstm

                else samples.iloc[index].to_numpy()
            )

            explanation = self.explain_individual(

                shap_values[index],

                base_values[index],

                predictions[index],

                features,

                feature_values,

                task
            )

            row = metadata.iloc[position]

            explanation["symbol"] = str(
                row.get("symbol", "unknown")
            )

            explanation["date"] = str(
                row.get("date", "unknown")
            )

            explanation["feature_value_context"] = (

                "last_sequence_timestep"

                if is_lstm

                else "preprocessed_model_input"
            )

            individual.append(explanation)

        report = {

            "status": "completed",

            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "model": model_name,

            "horizon": horizon,

            "task": task,

            "method": method,

            "feature_count": len(features),

            "explained_samples": len(samples),

            "background_samples": (

                min(len(background), 10)

                if is_lstm

                else len(background)
            ),

            "global_feature_importance": importance,

            "top_features": importance[
                :self.TOP_FEATURES
            ],

            "individual_explanations": individual
        }

        report = self.json_safe(report)

        self.MODEL_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        report_path = (

            self.MODEL_DIR

            / f"shap_{task}_{horizon}d.json"
        )

        report_path.write_text(

            json.dumps(

                report,

                indent=4,

                allow_nan=False
            ),

            encoding="utf-8"
        )

        importance_path = (

            self.MODEL_DIR

            / f"shap_importance_{task}_{horizon}d.csv"
        )

        pd.DataFrame(importance).to_csv(

            importance_path,

            index=False
        )

        print("\nTOP 15 IMPORTANT FEATURES")

        for item in importance[:15]:

            print(

                f"{item['rank']:2d}. "

                f"{item['feature']:30s} "

                f"{item['importance_percent']:.4f}%"
            )

        print("\nReport saved:", report_path)

        print("\nSHAP EXPLAINABILITY COMPLETED")

        return report


shap_engine = SHAPEngine()


if __name__ == "__main__":

    shap_engine.run(
        horizon=5,
        task="classification"
    )
