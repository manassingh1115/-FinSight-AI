
import json
import joblib
import numpy as np
import pandas as pd

from datetime import datetime, timezone

from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

from backend.ml.config import ml_config

from backend.ml.feature_engineering import (
    feature_service
)

from backend.ml.target_generation import (
    target_service
)


class PreprocessingError(Exception):
    pass


class PreprocessingService:

    def __init__(self):

        self.config = ml_config

        self.config.initialize_directories()

    # =====================================
    # PREPARE LABELED DATASET
    # =====================================

    def prepare_dataset(self, df, horizon):

        target_service.validate_horizon(horizon)

        df = df.copy()

        columns = target_service.get_target_columns(
            horizon
        )

        df["date"] = pd.to_datetime(
            df["date"], errors="raise"
        )

        df[columns["target_date"]] = pd.to_datetime(
            df[columns["target_date"]],
            errors="raise"
        )

        df = target_service.get_labeled_dataset(
            df, horizon
        )

        df = df.replace(
            [np.inf, -np.inf], np.nan
        )

        df = df.dropna(
            subset=[
                "symbol",
                "date",
                columns["regression"],
                columns["classification"],
                columns["target_date"]
            ]
        )

        if df.duplicated(
            ["symbol", "date"]
        ).any():

            raise PreprocessingError(
                "Duplicate stock-date records"
            )

        # Remove initial indicator warm-up rows.

        df = df.dropna(
            subset=["sma_200"]
        )

        if df.empty:

            raise PreprocessingError(
                "No usable labeled observations"
            )

        if not (
            df[columns["target_date"]] > df["date"]
        ).all():

            raise PreprocessingError(
                "Invalid target dates"
            )

        return df.sort_values(
            ["date", "symbol"]
        ).reset_index(drop=True)

    # =====================================
    # CHRONOLOGICAL DATA SPLITTING
    # =====================================

    def chronological_split(self, df, horizon):

        columns = target_service.get_target_columns(
            horizon
        )

        target_date = columns["target_date"]

        dates = pd.DatetimeIndex(
            df["date"].unique()
        ).sort_values()

        total_dates = len(dates)

        if total_dates < 100:

            raise PreprocessingError(
                "Insufficient historical dates"
            )

        train_end = int(
            total_dates * self.config.TRAIN_RATIO
        )

        validation_end = int(
            total_dates * (
                self.config.TRAIN_RATIO
                + self.config.VALIDATION_RATIO
            )
        )

        validation_start = dates[train_end]

        test_start = dates[validation_end]

        train = df[
            df["date"] < validation_start
        ].copy()

        validation = df[
            (df["date"] >= validation_start)
            & (df["date"] < test_start)
        ].copy()

        test = df[
            df["date"] >= test_start
        ].copy()

        original_train = len(train)

        original_validation = len(validation)

        # Purge overlapping future target windows.

        train = train[
            train[target_date] < validation_start
        ].copy()

        validation = validation[
            validation[target_date] < test_start
        ].copy()

        if any(
            part.empty
            for part in [train, validation, test]
        ):

            raise PreprocessingError(
                "One or more dataset splits are empty"
            )

        splits = {
            "train": train.reset_index(drop=True),
            "validation": validation.reset_index(
                drop=True
            ),
            "test": test.reset_index(drop=True)
        }

        metadata = {
            "validation_start": (
                validation_start.strftime("%Y-%m-%d")
            ),
            "test_start": (
                test_start.strftime("%Y-%m-%d")
            ),
            "purged_training_records": (
                original_train - len(train)
            ),
            "purged_validation_records": (
                original_validation - len(validation)
            )
        }

        return splits, metadata

    # =====================================
    # SELECT MODEL FEATURES
    # =====================================

    def select_features(self, train):

        candidates = (
            feature_service.get_feature_columns(train)
        )

        features = []

        for column in candidates:

            # Remove entirely missing features.

            if train[column].notna().sum() == 0:
                continue

            # Remove constant training features.

            if train[column].nunique(dropna=True) <= 1:
                continue

            features.append(column)

        if not features:

            raise PreprocessingError(
                "No usable model features"
            )

        if any(
            column.startswith(
                ("future_", "target_", "label_")
            )
            for column in features
        ):

            raise PreprocessingError(
                "Target leakage detected"
            )

        return features

    # =====================================
    # CREATE PREPROCESSING PIPELINE
    # =====================================

    @staticmethod
    def create_pipeline():

        return Pipeline([
            (
                "imputer",
                SimpleImputer(strategy="median")
            ),
            (
                "scaler",
                StandardScaler()
            )
        ])

    # =====================================
    # TRANSFORM DATASET
    # =====================================

    def transform_split(
        self,
        df,
        features,
        pipeline,
        horizon
    ):

        columns = target_service.get_target_columns(
            horizon
        )

        X = pipeline.transform(
            df[features]
        )

        X = pd.DataFrame(
            X,
            columns=features,
            index=df.index
        )

        y_regression = df[
            columns["regression"]
        ].astype(float)

        y_classification = df[
            columns["classification"]
        ].astype(int)

        if not np.isfinite(X.to_numpy()).all():

            raise PreprocessingError(
                "Invalid transformed feature values"
            )

        if not np.isfinite(y_regression).all():

            raise PreprocessingError(
                "Invalid regression targets"
            )

        if not y_classification.isin([0, 1]).all():

            raise PreprocessingError(
                "Invalid classification targets"
            )

        return {
            "X": X,

            "y_regression": y_regression,

            "y_classification": y_classification,

            "metadata": df[
                [
                    "symbol",
                    "date",
                    "close",
                    columns["target_date"]
                ]
            ].copy()
        }

    # =====================================
    # VALIDATE CHRONOLOGICAL SPLITS
    # =====================================

    def validate_splits(self, splits, horizon):

        target_date = (
            target_service.get_target_columns(
                horizon
            )["target_date"]
        )

        train = splits["train"]

        validation = splits["validation"]

        test = splits["test"]

        if not (
            train["date"].max()
            < validation["date"].min()
        ):

            raise PreprocessingError(
                "Training-validation date overlap"
            )

        if not (
            validation["date"].max()
            < test["date"].min()
        ):

            raise PreprocessingError(
                "Validation-test date overlap"
            )

        if not (
            train[target_date].max()
            < validation["date"].min()
        ):

            raise PreprocessingError(
                "Training target leakage detected"
            )

        if not (
            validation[target_date].max()
            < test["date"].min()
        ):

            raise PreprocessingError(
                "Validation target leakage detected"
            )

        return True

    # =====================================
    # BUILD ML DATASETS
    # =====================================

    def build_datasets(self, df=None, horizon=None):

        if horizon is None:

            horizon = self.config.DEFAULT_HORIZON

        if df is None:

            df = target_service.load_target_dataset()

        prepared = self.prepare_dataset(
            df, horizon
        )

        splits, split_metadata = (
            self.chronological_split(
                prepared, horizon
            )
        )

        self.validate_splits(
            splits, horizon
        )

        features = self.select_features(
            splits["train"]
        )

        pipeline = self.create_pipeline()

        # Fit ONLY on training observations.

        pipeline.fit(
            splits["train"][features]
        )

        datasets = {}

        for name, split in splits.items():

            datasets[name] = self.transform_split(
                split,
                features,
                pipeline,
                horizon
            )

        metadata = {
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "horizon": horizon,

            "original_records": len(df),

            "prepared_records": len(prepared),

            "feature_count": len(features),

            "feature_columns": features,

            "split_strategy": "chronological_purged",

            "imputation": "training_median",

            "scaling": "training_standard_scaler",

            **split_metadata,

            "splits": {}
        }

        for name, split in splits.items():

            directions = datasets[name][
                "y_classification"
            ]

            metadata["splits"][name] = {

                "records": len(split),

                "stocks": int(
                    split["symbol"].nunique()
                ),

                "start_date": (
                    split["date"].min()
                    .strftime("%Y-%m-%d")
                ),

                "end_date": (
                    split["date"].max()
                    .strftime("%Y-%m-%d")
                ),

                "upward_records": int(
                    (directions == 1).sum()
                ),

                "non_upward_records": int(
                    (directions == 0).sum()
                )
            }

        return datasets, pipeline, metadata

    # =====================================
    # SAVE PREPROCESSED DATASETS
    # =====================================

    def save_datasets(
        self,
        datasets,
        pipeline,
        metadata
    ):

        horizon = metadata["horizon"]

        directory = (
            self.config.PROCESSED_DATA_DIR
            / f"horizon_{horizon}d"
        )

        directory.mkdir(
            parents=True, exist_ok=True
        )

        for name, dataset in datasets.items():

            output = dataset["metadata"].copy()

            output = pd.concat(
                [
                    output,
                    dataset["X"]
                ],
                axis=1
            )

            output["future_return"] = (
                dataset["y_regression"]
            )

            output["future_direction"] = (
                dataset["y_classification"]
            )

            path = directory / f"{name}.csv"

            temporary_path = path.with_suffix(
                ".csv.tmp"
            )

            output.to_csv(
                temporary_path,
                index=False,
                date_format="%Y-%m-%d"
            )

            temporary_path.replace(path)

        pipeline_path = (
            self.config.MODEL_DIR
            / f"preprocessor_{horizon}d.joblib"
        )

        temporary_pipeline = (
            pipeline_path.with_suffix(".joblib.tmp")
        )

        joblib.dump(
            pipeline,
            temporary_pipeline
        )

        temporary_pipeline.replace(pipeline_path)

        metadata["preprocessor_path"] = str(
            pipeline_path
        )

        metadata_path = (
            directory / "preprocessing_metadata.json"
        )

        temporary_metadata = (
            metadata_path.with_suffix(".json.tmp")
        )

        with open(
            temporary_metadata,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                metadata,
                file,
                indent=4,
                allow_nan=False
            )

        temporary_metadata.replace(metadata_path)

        return str(directory)

    # =====================================
    # LOAD PREPROCESSED DATASETS
    # =====================================

    def load_datasets(self, horizon=None):

        if horizon is None:

            horizon = self.config.DEFAULT_HORIZON

        target_service.validate_horizon(horizon)

        directory = (
            self.config.PROCESSED_DATA_DIR
            / f"horizon_{horizon}d"
        )

        metadata_path = (
            directory / "preprocessing_metadata.json"
        )

        if not metadata_path.exists():

            raise PreprocessingError(
                "Preprocessed dataset not found"
            )

        with open(
            metadata_path,
            "r",
            encoding="utf-8"
        ) as file:

            metadata = json.load(file)

        features = metadata["feature_columns"]

        target_date = f"target_date_{horizon}d"

        datasets = {}

        for name in [
            "train", "validation", "test"
        ]:

            df = pd.read_csv(
                directory / f"{name}.csv",
                parse_dates=[
                    "date",
                    target_date
                ]
            )

            datasets[name] = {

                "X": df[features].copy(),

                "y_regression": df[
                    "future_return"
                ].astype(float),

                "y_classification": df[
                    "future_direction"
                ].astype(int),

                "metadata": df[
                    [
                        "symbol",
                        "date",
                        "close",
                        target_date
                    ]
                ].copy()
            }

        return datasets, metadata

    # =====================================
    # LOAD SAVED PREPROCESSOR
    # =====================================

    def load_preprocessor(self, horizon=None):

        if horizon is None:

            horizon = self.config.DEFAULT_HORIZON

        target_service.validate_horizon(horizon)

        path = (
            self.config.MODEL_DIR
            / f"preprocessor_{horizon}d.joblib"
        )

        if not path.exists():

            raise PreprocessingError(
                "Saved preprocessor not found"
            )

        # Load only trusted, locally generated files.

        return joblib.load(path)

    # =====================================
    # COMPLETE EXECUTION
    # =====================================

    def run(self, horizon=None):

        datasets, pipeline, metadata = (
            self.build_datasets(
                horizon=horizon
            )
        )

        directory = self.save_datasets(
            datasets,
            pipeline,
            metadata
        )

        print("\n" + "=" * 55)

        print("FINSIGHT AI - DATA PREPROCESSING")

        print("=" * 55)

        print(
            "Prediction horizon:",
            metadata["horizon"]
        )

        print(
            "Model features:",
            metadata["feature_count"]
        )

        print(
            "Original records:",
            metadata["original_records"]
        )

        print(
            "Prepared records:",
            metadata["prepared_records"]
        )

        for name, details in metadata[
            "splits"
        ].items():

            print(f"\n{name.upper()} DATASET")

            print(
                "Records:",
                details["records"]
            )

            print(
                "Start date:",
                details["start_date"]
            )

            print(
                "End date:",
                details["end_date"]
            )

            print(
                "Stocks:",
                details["stocks"]
            )

        print(
            "\nPurged training records:",
            metadata["purged_training_records"]
        )

        print(
            "Purged validation records:",
            metadata["purged_validation_records"]
        )

        print("\nData leakage validation: PASSED")

        print("Missing value handling: COMPLETED")

        print("Feature scaling: COMPLETED")

        print("Dataset directory:", directory)

        return datasets, metadata


preprocessing_service = PreprocessingService()


if __name__ == "__main__":

    for horizon in ml_config.PREDICTION_HORIZONS:

        preprocessing_service.run(horizon)

    print("\nALL PREPROCESSING TASKS COMPLETED")
