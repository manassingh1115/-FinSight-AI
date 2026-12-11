
import json
import numpy as np
import pandas as pd

from datetime import datetime, timezone

from backend.ml.config import ml_config

from backend.ml.feature_engineering import (
    feature_service
)


class TargetGenerationError(Exception):
    pass


class TargetGenerationService:

    def __init__(self):

        self.config = ml_config

        self.config.initialize_directories()

    # =====================================
    # VALIDATE PREDICTION HORIZON
    # =====================================

    def validate_horizon(self, horizon):

        if horizon not in self.config.PREDICTION_HORIZONS:

            raise TargetGenerationError(
                f"Unsupported prediction horizon: {horizon}"
            )

        return horizon

    # =====================================
    # GENERATE FUTURE RETURN
    # =====================================

    def calculate_future_return(
        self,
        close,
        horizon
    ):

        self.validate_horizon(horizon)

        future_close = close.shift(-horizon)

        valid_close = close.where(close > 0)

        return (
            (future_close / valid_close) - 1
        ) * 100

    # =====================================
    # GENERATE CLASSIFICATION TARGET
    # =====================================

    @staticmethod
    def calculate_future_direction(
        future_return
    ):

        direction = pd.Series(
            pd.NA,
            index=future_return.index,
            dtype="Int64"
        )

        valid = future_return.notna()

        direction.loc[valid] = (
            future_return.loc[valid] > 0
        ).astype(int)

        return direction

    # =====================================
    # GENERATE TARGETS FOR ONE STOCK
    # =====================================

    def build_stock_targets(self, df):

        if df.empty:

            raise TargetGenerationError(
                "Empty feature dataset"
            )

        required = {"symbol", "date", "close"}

        if not required.issubset(df.columns):

            raise TargetGenerationError(
                "Required columns are missing"
            )

        if (
            df["symbol"].isna().any()
            or df["symbol"].nunique() != 1
        ):

            raise TargetGenerationError(
                "Only one stock is allowed"
            )

        df = df.copy()

        df["date"] = pd.to_datetime(
            df["date"],
            errors="raise"
        )

        df["close"] = pd.to_numeric(
            df["close"],
            errors="raise"
        )

        if df["date"].isna().any():

            raise TargetGenerationError(
                "Missing trading dates"
            )

        if df["date"].duplicated().any():

            raise TargetGenerationError(
                "Duplicate trading dates"
            )

        if (
            not np.isfinite(df["close"]).all()
            or (df["close"] <= 0).any()
        ):

            raise TargetGenerationError(
                "Invalid closing prices"
            )

        df = df.sort_values(
            "date"
        ).reset_index(drop=True)

        for horizon in self.config.PREDICTION_HORIZONS:

            return_column = (
                f"future_return_{horizon}d"
            )

            direction_column = (
                f"future_direction_{horizon}d"
            )

            price_column = (
                f"future_close_{horizon}d"
            )

            date_column = (
                f"target_date_{horizon}d"
            )

            # Future closing price

            df[price_column] = (
                df["close"].shift(-horizon)
            )

            # Regression target

            df[return_column] = (
                self.calculate_future_return(
                    df["close"],
                    horizon
                )
            )

            # Classification target

            df[direction_column] = (
                self.calculate_future_direction(
                    df[return_column]
                )
            )

            # Target completion date

            df[date_column] = (
                df["date"].shift(-horizon)
            )

        return df

    # =====================================
    # COMPLETE TARGET DATASET
    # =====================================

    def build_target_dataset(self, df=None):

        if df is None:

            df = (
                feature_service
                .load_feature_dataset()
            )

        if df.empty:

            raise TargetGenerationError(
                "Feature dataset is empty"
            )

        if df["symbol"].isna().any():

            raise TargetGenerationError(
                "Missing stock symbols"
            )

        datasets = []

        symbols = sorted(
            df["symbol"].unique()
        )

        print("\n" + "=" * 55)
        print("FINSIGHT AI - TARGET GENERATION")
        print("=" * 55)

        for index, symbol in enumerate(
            symbols, start=1
        ):

            print(
                f"[{index}/{len(symbols)}] "
                f"Processing {symbol}..."
            )

            stock_df = df[
                df["symbol"] == symbol
            ].copy()

            result = self.build_stock_targets(
                stock_df
            )

            datasets.append(result)

            print(
                f"SUCCESS: {len(result)} records"
            )

        combined = pd.concat(
            datasets,
            ignore_index=True
        )

        return combined.sort_values(
            ["symbol", "date"]
        ).reset_index(drop=True)

    # =====================================
    # GET TARGET COLUMN NAMES
    # =====================================

    def get_target_columns(self, horizon):

        self.validate_horizon(horizon)

        return {
            "regression": (
                f"future_return_{horizon}d"
            ),

            "classification": (
                f"future_direction_{horizon}d"
            ),

            "future_price": (
                f"future_close_{horizon}d"
            ),

            "target_date": (
                f"target_date_{horizon}d"
            )
        }

    # =====================================
    # SELECT LABELED DATA
    # =====================================

    def get_labeled_dataset(
        self,
        df,
        horizon=None
    ):

        if horizon is None:

            horizon = self.config.DEFAULT_HORIZON

        columns = self.get_target_columns(
            horizon
        )

        required = list(columns.values())

        if not set(required).issubset(df.columns):

            raise TargetGenerationError(
                "Target columns are missing"
            )

        labeled = df.dropna(
            subset=required
        ).copy()

        return labeled.reset_index(drop=True)

    # =====================================
    # TARGET DISTRIBUTION
    # =====================================

    def get_target_statistics(
        self,
        df,
        horizon
    ):

        columns = self.get_target_columns(
            horizon
        )

        labeled = self.get_labeled_dataset(
            df,
            horizon
        )

        returns = labeled[
            columns["regression"]
        ]

        directions = labeled[
            columns["classification"]
        ]

        total = len(labeled)

        upward = int(
            (directions == 1).sum()
        )

        downward = int(
            (directions == 0).sum()
        )

        return {
            "horizon": horizon,

            "total_records": len(df),

            "labeled_records": total,

            "unlabeled_records": (
                len(df) - total
            ),

            "upward_records": upward,

            "non_upward_records": downward,

            "upward_percent": (
                round(upward / total * 100, 4)
                if total else 0
            ),

            "non_upward_percent": (
                round(downward / total * 100, 4)
                if total else 0
            ),

            "mean_future_return": (
                round(float(returns.mean()), 4)
                if total else None
            ),

            "median_future_return": (
                round(float(returns.median()), 4)
                if total else None
            ),

            "return_std": (
                round(float(returns.std()), 4)
                if total > 1 else None
            ),

            "minimum_return": (
                round(float(returns.min()), 4)
                if total else None
            ),

            "maximum_return": (
                round(float(returns.max()), 4)
                if total else None
            )
        }

    # =====================================
    # VALIDATE TARGET DATASET
    # =====================================

    def validate_dataset(self, df):

        if df.empty:

            raise TargetGenerationError(
                "Target dataset is empty"
            )

        if df.duplicated(
            ["symbol", "date"]
        ).any():

            raise TargetGenerationError(
                "Duplicate stock-date records"
            )

        for horizon in self.config.PREDICTION_HORIZONS:

            columns = self.get_target_columns(
                horizon
            )

            for symbol, stock in df.groupby("symbol"):

                stock = stock.sort_values(
                    "date"
                ).reset_index(drop=True)

                expected_price = (
                    stock["close"].shift(-horizon)
                )

                expected_date = (
                    stock["date"].shift(-horizon)
                )

                expected_return = (
                    self.calculate_future_return(
                        stock["close"],
                        horizon
                    )
                )

                expected_direction = (
                    self.calculate_future_direction(
                        expected_return
                    )
                )

                if not np.allclose(
                    stock[columns["future_price"]],
                    expected_price,
                    equal_nan=True
                ):

                    raise TargetGenerationError(
                        f"{symbol}: invalid future prices"
                    )

                if not stock[
                    columns["target_date"]
                ].equals(expected_date):

                    raise TargetGenerationError(
                        f"{symbol}: invalid target dates"
                    )

                if not np.allclose(
                    stock[columns["regression"]],
                    expected_return,
                    equal_nan=True
                ):

                    raise TargetGenerationError(
                        f"{symbol}: invalid future returns"
                    )

                actual_direction = stock[
                    columns["classification"]
                ].astype("Int64")

                if not actual_direction.equals(
                    expected_direction
                ):

                    raise TargetGenerationError(
                        f"{symbol}: invalid directions"
                    )

        return True

    # =====================================
    # SAVE TARGET DATASET
    # =====================================

    def save_target_dataset(self, df):

        self.validate_dataset(df)

        path = (
            self.config.PROCESSED_DATA_DIR
            / "labeled_dataset.csv"
        )

        temporary_path = path.with_suffix(
            ".csv.tmp"
        )

        df.to_csv(
            temporary_path,
            index=False,
            date_format="%Y-%m-%d"
        )

        temporary_path.replace(path)

        feature_columns = (
            feature_service.get_feature_columns(df)
        )

        metadata = {

            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "total_records": len(df),

            "total_columns": len(df.columns),

            "total_stocks": int(
                df["symbol"].nunique()
            ),

            "model_feature_count": len(
                feature_columns
            ),

            "feature_columns": feature_columns,

            "prediction_horizons": (
                self.config.PREDICTION_HORIZONS
            ),

            "default_horizon": (
                self.config.DEFAULT_HORIZON
            ),

            "return_unit": "percent",

            "classification_labels": {
                "0": "non_upward",
                "1": "upward"
            },

            "target_statistics": {
                str(horizon): (
                    self.get_target_statistics(
                        df,
                        horizon
                    )
                )

                for horizon in
                self.config.PREDICTION_HORIZONS
            },

            "dataset_path": str(path)
        }

        metadata_path = (
            self.config.PROCESSED_DATA_DIR
            / "target_metadata.json"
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

        return metadata

    # =====================================
    # LOAD TARGET DATASET
    # =====================================

    def load_target_dataset(self):

        path = (
            self.config.PROCESSED_DATA_DIR
            / "labeled_dataset.csv"
        )

        if not path.exists():

            raise TargetGenerationError(
                "Labeled dataset not found"
            )

        date_columns = ["date"]

        date_columns.extend(
            f"target_date_{horizon}d"

            for horizon in
            self.config.PREDICTION_HORIZONS
        )

        direction_types = {
            f"future_direction_{horizon}d": "Int64"

            for horizon in
            self.config.PREDICTION_HORIZONS
        }

        df = pd.read_csv(
            path,
            parse_dates=date_columns,
            dtype=direction_types
        )

        return df.sort_values(
            ["symbol", "date"]
        ).reset_index(drop=True)

    # =====================================
    # COMPLETE EXECUTION
    # =====================================

    def run(self):

        df = self.build_target_dataset()

        metadata = self.save_target_dataset(df)

        print("\n" + "=" * 55)
        print("TARGET GENERATION COMPLETED")
        print("=" * 55)

        print(
            "Total records:",
            metadata["total_records"]
        )

        print(
            "Total stocks:",
            metadata["total_stocks"]
        )

        print(
            "Model features:",
            metadata["model_feature_count"]
        )

        for horizon in self.config.PREDICTION_HORIZONS:

            statistics = metadata[
                "target_statistics"
            ][str(horizon)]

            print(f"\n{horizon}-DAY TARGET")

            print(
                "Labeled records:",
                statistics["labeled_records"]
            )

            print(
                "Unlabeled records:",
                statistics["unlabeled_records"]
            )

            print(
                "Upward percentage:",
                statistics["upward_percent"]
            )

            print(
                "Non-upward percentage:",
                statistics["non_upward_percent"]
            )

        print("\nTarget validation: PASSED")

        print(
            "Dataset:",
            metadata["dataset_path"]
        )

        return df, metadata


target_service = TargetGenerationService()


if __name__ == "__main__":

    df, metadata = target_service.run()

    print("\nTARGET PREVIEW:\n")

    print(
        df[
            [
                "symbol",
                "date",
                "close",
                "future_close_5d",
                "future_return_5d",
                "future_direction_5d",
                "target_date_5d"
            ]
        ].tail(15).to_string(index=False)
    )
