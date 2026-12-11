
import numpy as np
import pandas as pd

from pathlib import Path

from backend.ml.config import ml_config
from backend.ml.preprocessing import preprocessing_service


class LSTMSequenceError(Exception):
    pass


class LSTMSequenceService:

    LOOKBACK = 60
    SPLITS = ("train", "validation", "test")

    def __init__(self):
        self.config = ml_config
        self.processed_dir = Path("data/processed")

    # =====================================
    # LOAD AND VALIDATE SPLIT
    # =====================================

    def load_split(self, dataset, horizon, split):

        path = (
            self.processed_dir
            / f"horizon_{horizon}d"
            / f"{split}.csv"
        )

        if not path.exists():
            raise LSTMSequenceError(
                f"Missing dataset: {path}"
            )

        df = pd.read_csv(path)

        target_date = f"target_date_{horizon}d"

        required = [
            "symbol",
            "date",
            target_date,
            "future_return",
            "future_direction"
        ]

        missing = [
            c for c in required
            if c not in df.columns
        ]

        if missing:
            raise LSTMSequenceError(
                f"Missing columns: {missing}"
            )

        X = dataset["X"].reset_index(drop=True)

        y_reg = np.asarray(
            dataset["y_regression"],
            dtype=float
        ).reshape(-1)

        y_cls = np.asarray(
            dataset["y_classification"],
            dtype=int
        ).reshape(-1)

        if not (
            len(df) == len(X)
            == len(y_reg) == len(y_cls)
        ):
            raise LSTMSequenceError(
                f"{split}: dataset length mismatch"
            )

        if not np.allclose(
            df["future_return"].to_numpy(dtype=float),
            y_reg
        ):
            raise LSTMSequenceError(
                f"{split}: regression target mismatch"
            )

        if not np.array_equal(
            df["future_direction"].to_numpy(),
            y_cls
        ):
            raise LSTMSequenceError(
                f"{split}: classification target mismatch"
            )

        features = X.columns.tolist()

        forbidden = {
            "symbol",
            "date",
            "future_return",
            "future_direction"
        }

        if any(
            c in forbidden
            or c.startswith("target_date")
            or c.startswith("future_")
            for c in features
        ):
            raise LSTMSequenceError(
                "Potential target leakage detected"
            )

        if not set(features).issubset(df.columns):
            raise LSTMSequenceError(
                "CSV feature columns do not match"
            )

        if not np.allclose(
            df[features].to_numpy(dtype=float),
            X.to_numpy(dtype=float),
            rtol=1e-5,
            atol=1e-7
        ):
            raise LSTMSequenceError(
                "CSV and loaded feature rows differ"
            )

        metadata = df[required].copy()

        metadata["date"] = pd.to_datetime(
            metadata["date"],
            errors="raise"
        )

        metadata[target_date] = pd.to_datetime(
            metadata[target_date],
            errors="raise"
        )

        if metadata.isna().any().any():
            raise LSTMSequenceError(
                f"{split}: missing metadata"
            )

        if metadata.duplicated(
            ["symbol", "date"]
        ).any():
            raise LSTMSequenceError(
                f"{split}: duplicate stock dates"
            )

        if not (
            metadata[target_date] > metadata["date"]
        ).all():
            raise LSTMSequenceError(
                f"{split}: invalid target dates"
            )

        if not np.isfinite(
            X.to_numpy(dtype=float)
        ).all():
            raise LSTMSequenceError(
                f"{split}: invalid features"
            )

        if not np.isfinite(y_reg).all():
            raise LSTMSequenceError(
                f"{split}: invalid return targets"
            )

        if not np.isin(y_cls, [0, 1]).all():
            raise LSTMSequenceError(
                f"{split}: invalid direction targets"
            )

        return X, metadata

    # =====================================
    # VALIDATE CHRONOLOGICAL BOUNDARIES
    # =====================================

    @staticmethod
    def validate_boundary(
        earlier,
        later,
        horizon
    ):

        target_date = f"target_date_{horizon}d"

        latest_target = earlier[target_date].max()
        earliest_next = later["date"].min()

        if latest_target >= earliest_next:
            raise LSTMSequenceError(
                "Target leakage across split boundary: "
                f"{latest_target} >= {earliest_next}"
            )

        return True

    # =====================================
    # BUILD STOCK-SPECIFIC SEQUENCES
    # =====================================

    def build_sequences(
        self,
        X,
        metadata,
        horizon
    ):

        target_date = f"target_date_{horizon}d"

        feature_values = X.to_numpy(
            dtype=np.float32
        )

        sequences = []
        regression_targets = []
        classification_targets = []
        sequence_metadata = []

        metadata = metadata.reset_index(drop=True)

        for symbol, group in metadata.groupby(
            "symbol",
            sort=True
        ):

            group = group.sort_values("date")

            positions = group.index.to_numpy()

            if len(positions) < self.LOOKBACK:
                continue

            for end in range(
                self.LOOKBACK - 1,
                len(positions)
            ):

                start = end - self.LOOKBACK + 1

                window_positions = positions[
                    start:end + 1
                ]

                sequence = feature_values[
                    window_positions
                ]

                last_position = positions[end]

                row = metadata.iloc[last_position]

                sequences.append(sequence)

                regression_targets.append(
                    float(row["future_return"])
                )

                classification_targets.append(
                    int(row["future_direction"])
                )

                sequence_metadata.append({
                    "symbol": str(symbol),

                    "window_start": metadata.iloc[
                        window_positions[0]
                    ]["date"],

                    "date": row["date"],

                    "target_date": row[target_date],

                    "row_position": int(last_position)
                })

        if not sequences:
            raise LSTMSequenceError(
                "No valid LSTM sequences generated"
            )

        result = {
            "X": np.asarray(
                sequences,
                dtype=np.float32
            ),

            "y_regression": np.asarray(
                regression_targets,
                dtype=np.float32
            ),

            "y_classification": np.asarray(
                classification_targets,
                dtype=np.int32
            ),

            "metadata": pd.DataFrame(
                sequence_metadata
            ),

            "feature_columns": X.columns.tolist()
        }

        self.validate_sequences(result)

        return result

    # =====================================
    # VALIDATE GENERATED SEQUENCES
    # =====================================

    def validate_sequences(self, dataset):

        X = dataset["X"]

        if X.ndim != 3:
            raise LSTMSequenceError(
                "Expected three-dimensional sequences"
            )

        if X.shape[1] != self.LOOKBACK:
            raise LSTMSequenceError(
                "Invalid sequence length"
            )

        if not (
            len(X)
            == len(dataset["y_regression"])
            == len(dataset["y_classification"])
            == len(dataset["metadata"])
        ):
            raise LSTMSequenceError(
                "Sequence length mismatch"
            )

        if not np.isfinite(X).all():
            raise LSTMSequenceError(
                "Non-finite sequence values"
            )

        if not np.isfinite(
            dataset["y_regression"]
        ).all():
            raise LSTMSequenceError(
                "Invalid regression targets"
            )

        if not np.isin(
            dataset["y_classification"],
            [0, 1]
        ).all():
            raise LSTMSequenceError(
                "Invalid classification targets"
            )

        meta = dataset["metadata"]

        if not (
            meta["window_start"] <= meta["date"]
        ).all():
            raise LSTMSequenceError(
                "Invalid sequence chronology"
            )

        if not (
            meta["date"] < meta["target_date"]
        ).all():
            raise LSTMSequenceError(
                "Invalid target chronology"
            )

        return True

    # =====================================
    # PREPARE SEQUENCE DATASETS
    # =====================================

    def prepare(
        self,
        horizon=5,
        include_test=False
    ):

        if horizon not in self.config.PREDICTION_HORIZONS:
            raise LSTMSequenceError(
                "Unsupported prediction horizon"
            )

        datasets, metadata = (
            preprocessing_service.load_datasets(
                horizon
            )
        )

        splits = (
            self.SPLITS
            if include_test
            else ("train", "validation")
        )

        loaded = {}
        results = {}

        for split in splits:

            X, meta = self.load_split(
                datasets[split],
                horizon,
                split
            )

            loaded[split] = (X, meta)

        self.validate_boundary(
            loaded["train"][1],
            loaded["validation"][1],
            horizon
        )

        if include_test:
            self.validate_boundary(
                loaded["validation"][1],
                loaded["test"][1],
                horizon
            )

        reference_features = list(
            loaded["train"][0].columns
        )

        for split in splits:

            X, meta = loaded[split]

            if list(X.columns) != reference_features:
                raise LSTMSequenceError(
                    "Feature order mismatch"
                )

            results[split] = self.build_sequences(
                X,
                meta,
                horizon
            )

        return results, metadata

    # =====================================
    # PRINT DATASET SUMMARY
    # =====================================

    def print_summary(self, datasets):

        for split, dataset in datasets.items():

            print("\n" + split.upper())

            print(
                "Sequence shape:",
                dataset["X"].shape
            )

            print(
                "Regression targets:",
                dataset["y_regression"].shape
            )

            print(
                "Classification targets:",
                dataset["y_classification"].shape
            )

            print(
                "Stocks:",
                dataset["metadata"]["symbol"].nunique()
            )

            print(
                "Start date:",
                dataset["metadata"]["date"].min()
            )

            print(
                "End date:",
                dataset["metadata"]["date"].max()
            )

            print(
                "Upward samples:",
                int(dataset["y_classification"].sum())
            )


lstm_sequence_service = LSTMSequenceService()


if __name__ == "__main__":

    for horizon in ml_config.PREDICTION_HORIZONS:

        print("\n" + "=" * 55)

        print(
            "LSTM SEQUENCES - HORIZON:",
            horizon
        )

        datasets, metadata = (
            lstm_sequence_service.prepare(horizon)
        )

        lstm_sequence_service.print_summary(
            datasets
        )

    print("\nALL LSTM SEQUENCES GENERATED")
