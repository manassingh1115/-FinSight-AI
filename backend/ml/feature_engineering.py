
import json
import numpy as np
import pandas as pd

from datetime import datetime, timezone

from backend.ml.config import ml_config

from backend.ml.dataset_builder import (
    dataset_builder
)

from backend.services.technical_analysis import (
    technical_service
)

from backend.services.advanced_trend_analysis import (
    advanced_service
)


class FeatureEngineeringError(Exception):
    pass


class FeatureEngineeringService:

    BASE_COLUMNS = [
        "symbol",
        "date",
        "open",
        "high",
        "low",
        "close",
        "volume"
    ]

    RETURN_WINDOWS = [1, 3, 5, 10, 20]

    LAG_WINDOWS = [1, 2, 3, 5, 10]

    ROLLING_WINDOWS = [5, 10, 20, 50]

    SMA_WINDOWS = [20, 50, 200]

    EMA_WINDOWS = [12, 20, 26, 50]

    def __init__(self):

        self.config = ml_config

        self.config.initialize_directories()

    # =====================================
    # SAFE DIVISION
    # =====================================

    @staticmethod
    def safe_divide(numerator, denominator):

        return numerator / denominator.replace(
            0, np.nan
        )

    # =====================================
    # TECHNICAL INDICATORS
    # =====================================

    def add_technical_features(self, df):

        df = advanced_service.add_trend_indicators(df)

        df = advanced_service.add_momentum_indicators(df)

        df = advanced_service.add_volatility_indicators(df)

        df = advanced_service.add_volume_indicators(df)

        df = advanced_service.add_advanced_indicators(df)

        return df

    # =====================================
    # HISTORICAL RETURNS
    # =====================================

    def add_return_features(self, df):

        df = df.copy()

        close = df["close"]

        for window in self.RETURN_WINDOWS:

            df[f"return_{window}d"] = (
                close.pct_change(
                    periods=window,
                    fill_method=None
                )
            )

        df["log_return"] = np.log(
            close / close.shift(1)
        )

        return df

    # =====================================
    # LAGGED FEATURES
    # =====================================

    def add_lag_features(self, df):

        df = df.copy()

        for lag in self.LAG_WINDOWS:

            df[f"return_lag_{lag}"] = (
                df["return_1d"].shift(lag)
            )

            df[f"volume_change_lag_{lag}"] = (
                df["volume"]
                .pct_change(fill_method=None)
                .shift(lag)
            )

        return df

    # =====================================
    # ROLLING STATISTICS
    # =====================================

    def add_rolling_features(self, df):

        df = df.copy()

        returns = df["return_1d"]

        for window in self.ROLLING_WINDOWS:

            rolling = returns.rolling(
                window=window,
                min_periods=window
            )

            df[f"rolling_return_mean_{window}"] = (
                rolling.mean()
            )

            df[f"rolling_volatility_{window}"] = (
                rolling.std()
            )

            df[f"rolling_return_min_{window}"] = (
                rolling.min()
            )

            df[f"rolling_return_max_{window}"] = (
                rolling.max()
            )

            rolling_high = (
                df["high"].rolling(window).max()
            )

            rolling_low = (
                df["low"].rolling(window).min()
            )

            df[f"price_position_{window}"] = (
                self.safe_divide(
                    df["close"] - rolling_low,
                    rolling_high - rolling_low
                )
            )

        return df

    # =====================================
    # NORMALIZED TREND FEATURES
    # =====================================

    def add_trend_ratios(self, df):

        df = df.copy()

        close = df["close"]

        for window in self.SMA_WINDOWS:

            df[f"close_sma_ratio_{window}"] = (
                self.safe_divide(
                    close,
                    df[f"sma_{window}"]
                ) - 1
            )

        for window in self.EMA_WINDOWS:

            df[f"close_ema_ratio_{window}"] = (
                self.safe_divide(
                    close,
                    df[f"ema_{window}"]
                ) - 1
            )

        df["sma_20_50_ratio"] = (
            self.safe_divide(
                df["sma_20"],
                df["sma_50"]
            ) - 1
        )

        df["sma_50_200_ratio"] = (
            self.safe_divide(
                df["sma_50"],
                df["sma_200"]
            ) - 1
        )

        df["normalized_macd"] = (
            self.safe_divide(
                df["macd"], close
            )
        )

        df["normalized_macd_signal"] = (
            self.safe_divide(
                df["macd_signal"], close
            )
        )

        df["normalized_macd_histogram"] = (
            self.safe_divide(
                df["macd_histogram"], close
            )
        )

        return df

    # =====================================
    # MOMENTUM FEATURES
    # =====================================

    def add_momentum_features(self, df):

        df = df.copy()

        for window in [5, 10, 20]:

            previous_close = (
                df["close"].shift(window)
            )

            df[f"roc_{window}"] = (
                self.safe_divide(
                    df["close"] - previous_close,
                    previous_close
                ) * 100
            )

        df["rsi_change_5"] = (
            df["rsi_14"].diff(5)
        )

        df["stochastic_difference"] = (
            df["stochastic_k"]
            - df["stochastic_d"]
        )

        return df

    # =====================================
    # VOLUME FEATURES
    # =====================================

    def add_volume_features(self, df):

        df = df.copy()

        volume = df["volume"]

        for window in [5, 10, 20, 50]:

            average_volume = (
                volume.shift(1)
                .rolling(window)
                .mean()
            )

            df[f"volume_ratio_{window}"] = (
                self.safe_divide(
                    volume,
                    average_volume
                )
            )

        df["volume_return_1d"] = (
            volume.pct_change(fill_method=None)
        )

        df["volume_return_5d"] = (
            volume.pct_change(
                periods=5,
                fill_method=None
            )
        )

        df["close_vwap_ratio"] = (
            self.safe_divide(
                df["close"],
                df["rolling_vwap_20"]
            ) - 1
        )

        df["obv_change_normalized"] = (
            self.safe_divide(
                df["obv"].diff(5),
                volume.rolling(5).sum()
            )
        )

        return df

    # =====================================
    # CANDLESTICK FEATURES
    # =====================================

    def add_candlestick_features(self, df):

        df = df.copy()

        open_price = df["open"]

        close = df["close"]

        high = df["high"]

        low = df["low"]

        candle_range = high - low

        candle_body = close - open_price

        upper_shadow = (
            high
            - pd.concat(
                [open_price, close],
                axis=1
            ).max(axis=1)
        )

        lower_shadow = (
            pd.concat(
                [open_price, close],
                axis=1
            ).min(axis=1)
            - low
        )

        df["candle_body_ratio"] = (
            self.safe_divide(
                candle_body,
                open_price
            )
        )

        df["candle_range_ratio"] = (
            self.safe_divide(
                candle_range,
                open_price
            )
        )

        df["upper_shadow_ratio"] = (
            self.safe_divide(
                upper_shadow,
                candle_range
            )
        )

        df["lower_shadow_ratio"] = (
            self.safe_divide(
                lower_shadow,
                candle_range
            )
        )

        df["body_to_range_ratio"] = (
            self.safe_divide(
                candle_body.abs(),
                candle_range
            )
        )

        df["bullish_candle"] = (
            close > open_price
        ).astype(int)

        df["opening_gap"] = (
            self.safe_divide(
                open_price,
                close.shift(1)
            ) - 1
        )

        df["intraday_return"] = (
            self.safe_divide(
                close,
                open_price
            ) - 1
        )

        return df

    # =====================================
    # CALENDAR FEATURES
    # =====================================

    def add_calendar_features(self, df):

        df = df.copy()

        dates = pd.to_datetime(df["date"])

        df["day_of_week"] = dates.dt.dayofweek

        df["month"] = dates.dt.month

        df["quarter"] = dates.dt.quarter

        df["day_of_month"] = dates.dt.day

        df["is_monday"] = (
            dates.dt.dayofweek == 0
        ).astype(int)

        df["is_friday"] = (
            dates.dt.dayofweek == 4
        ).astype(int)

        df["weekday_sin"] = np.sin(
            2 * np.pi * df["day_of_week"] / 5
        )

        df["weekday_cos"] = np.cos(
            2 * np.pi * df["day_of_week"] / 5
        )

        df["month_sin"] = np.sin(
            2 * np.pi * (df["month"] - 1) / 12
        )

        df["month_cos"] = np.cos(
            2 * np.pi * (df["month"] - 1) / 12
        )

        return df

    # =====================================
    # SINGLE STOCK FEATURE PIPELINE
    # =====================================

    def build_stock_features(self, df):

        if df.empty:

            raise FeatureEngineeringError(
                "Empty historical dataset"
            )

        if df["symbol"].nunique() != 1:

            raise FeatureEngineeringError(
                "Only one stock is allowed"
            )

        symbol = df["symbol"].iloc[0]

        df = technical_service.prepare_data(
            df.to_dict(orient="records")
        )

        df["symbol"] = symbol

        df = self.add_technical_features(df)

        df = self.add_return_features(df)

        df = self.add_lag_features(df)

        df = self.add_rolling_features(df)

        df = self.add_trend_ratios(df)

        df = self.add_momentum_features(df)

        df = self.add_volume_features(df)

        df = self.add_candlestick_features(df)

        df = self.add_calendar_features(df)

        df = df.replace(
            [np.inf, -np.inf],
            np.nan
        )

        return df.reset_index(drop=True)

    # =====================================
    # MODEL FEATURE SELECTION
    # =====================================

    def get_feature_columns(self, df):

        # Exclude absolute price and volume
        # features for cross-stock comparability.

        excluded = set(self.BASE_COLUMNS)

        excluded.update([
            "price_range",
            "typical_price",
            "macd",
            "macd_signal",
            "macd_histogram",
            "bb_middle",
            "bb_upper",
            "bb_lower",
            "true_range",
            "atr_14",
            "obv",
            "obv_sma_20",
            "rolling_vwap_20",
            "volume_sma_20",
            "volume_sma_50",
            "plus_dm",
            "minus_dm",
            "support_20",
            "resistance_20",
            "donchian_upper",
            "donchian_lower",
            "donchian_middle"
        ])

        excluded.update(
            f"sma_{window}"
            for window in self.SMA_WINDOWS
        )

        excluded.update(
            f"ema_{window}"
            for window in self.EMA_WINDOWS
        )

        # Prevent accidental target leakage.

        return [
            column
            for column in df.columns
            if column not in excluded
            and not column.startswith(
                ("future_", "target_", "label_")
            )
            and pd.api.types.is_numeric_dtype(
                df[column]
            )
        ]

    # =====================================
    # COMPLETE DATASET PIPELINE
    # =====================================

    def build_feature_dataset(self, df=None):

        if df is None:

            df = dataset_builder.load_combined_dataset()

        if df.empty:

            raise FeatureEngineeringError(
                "No historical data available"
            )

        datasets = []

        symbols = sorted(
            df["symbol"].unique()
        )

        print("\n" + "=" * 55)

        print("FINSIGHT AI - FEATURE ENGINEERING")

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

            features = (
                self.build_stock_features(stock_df)
            )

            datasets.append(features)

            print(
                f"SUCCESS: {len(features)} rows, "
                f"{len(features.columns)} columns"
            )

        combined = pd.concat(
            datasets,
            ignore_index=True
        )

        combined = combined.sort_values(
            ["symbol", "date"]
        ).reset_index(drop=True)

        return combined

    # =====================================
    # SAVE FEATURE DATASET
    # =====================================

    def save_feature_dataset(self, df):

        path = (
            self.config.PROCESSED_DATA_DIR
            / "engineered_features.csv"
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
            self.get_feature_columns(df)
        )

        complete_rows = int(
            df[feature_columns]
            .notna()
            .all(axis=1)
            .sum()
        )

        metadata = {
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "total_records": len(df),

            "total_columns": len(df.columns),

            "model_feature_count": len(
                feature_columns
            ),

            "total_stocks": int(
                df["symbol"].nunique()
            ),

            "complete_feature_rows": complete_rows,

            "feature_columns": feature_columns,

            "missing_values": {
                column: int(count)
                for column, count in
                df.isna().sum().items()
                if count > 0
            },

            "dataset_path": str(path)
        }

        metadata_path = (
            self.config.PROCESSED_DATA_DIR
            / "feature_metadata.json"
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
    # LOAD FEATURE DATASET
    # =====================================

    def load_feature_dataset(self):

        path = (
            self.config.PROCESSED_DATA_DIR
            / "engineered_features.csv"
        )

        if not path.exists():

            raise FeatureEngineeringError(
                "Feature dataset not found"
            )

        return pd.read_csv(
            path,
            parse_dates=["date"]
        ).sort_values(
            ["symbol", "date"]
        ).reset_index(drop=True)

    # =====================================
    # COMPLETE EXECUTION
    # =====================================

    def run(self):

        df = self.build_feature_dataset()

        metadata = self.save_feature_dataset(df)

        print("\n" + "=" * 55)

        print("FEATURE ENGINEERING COMPLETED")

        print("=" * 55)

        print(
            "Total records:",
            metadata["total_records"]
        )

        print(
            "Total columns:",
            metadata["total_columns"]
        )

        print(
            "Model features:",
            metadata["model_feature_count"]
        )

        print(
            "Stocks:",
            metadata["total_stocks"]
        )

        print(
            "Complete feature rows:",
            metadata["complete_feature_rows"]
        )

        print(
            "Dataset:",
            metadata["dataset_path"]
        )

        return df, metadata


feature_service = FeatureEngineeringService()


if __name__ == "__main__":

    df, metadata = feature_service.run()

    print("\nFEATURE PREVIEW:\n")

    print(
        df[
            [
                "symbol",
                "date",
                "close",
                "rsi_14",
                "return_5d",
                "normalized_macd",
                "volume_ratio_20"
            ]
        ].tail(10).to_string(index=False)
    )
