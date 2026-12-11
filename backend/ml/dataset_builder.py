
import json
import logging
import time
import re

from datetime import datetime, timezone

import pandas as pd

from backend.ml.config import ml_config

from backend.services.technical_analysis import (
    technical_service
)


logger = logging.getLogger(__name__)


class DatasetBuilderError(Exception):
    pass


class DatasetBuilder:

    REQUIRED_COLUMNS = [
        "symbol",
        "date",
        "open",
        "high",
        "low",
        "close",
        "volume"
    ]

    MAX_RETRIES = 3
    RETRY_DELAY = 2
    REQUEST_DELAY = 1

    def __init__(self):

        self.config = ml_config

        self.config.initialize_directories()

    # =====================================
    # SYMBOL VALIDATION
    # =====================================

    @staticmethod
    def validate_symbol(symbol):

        symbol = symbol.strip().upper()

        if not re.fullmatch(
            r"[A-Z0-9.^=_-]{1,30}",
            symbol
        ):

            raise DatasetBuilderError(
                "Invalid stock symbol"
            )

        return symbol

    # =====================================
    # SAFE FILE NAME
    # =====================================

    def get_file_path(self, symbol):

        symbol = self.validate_symbol(symbol)

        return (
            self.config.RAW_DATA_DIR
            / f"{symbol}.csv"
        )

    # =====================================
    # DOWNLOAD HISTORICAL DATA
    # =====================================

    def download_stock_data(
        self,
        symbol,
        period=None
    ):

        symbol = self.validate_symbol(symbol)

        period = (
            period or self.config.DEFAULT_PERIOD
        )

        last_error = None

        for attempt in range(
            1, self.MAX_RETRIES + 1
        ):

            try:

                df = (
                    technical_service
                    .get_historical_dataframe(
                        symbol,
                        period
                    )
                )

                df = df.copy()

                df["symbol"] = symbol

                df = df[
                    self.REQUIRED_COLUMNS
                ].copy()

                df["date"] = pd.to_datetime(
                    df["date"],
                    errors="raise"
                )

                df = (
                    df.sort_values("date")
                    .reset_index(drop=True)
                )

                if len(df) < self.config.MIN_RECORDS:

                    raise DatasetBuilderError(
                        f"{symbol}: only {len(df)} "
                        f"historical records available"
                    )

                return df

            except Exception as error:

                last_error = error

                logger.warning(
                    "%s: attempt %s/%s failed: %s",
                    symbol,
                    attempt,
                    self.MAX_RETRIES,
                    error
                )

                if attempt < self.MAX_RETRIES:

                    time.sleep(
                        self.RETRY_DELAY * attempt
                    )

        raise DatasetBuilderError(
            f"Unable to download {symbol}"
        ) from last_error

    # =====================================
    # SAVE INDIVIDUAL STOCK DATA
    # =====================================

    def save_stock_data(self, df, symbol):

        path = self.get_file_path(symbol)

        temporary_path = path.with_suffix(
            ".csv.tmp"
        )

        df.to_csv(
            temporary_path,
            index=False,
            date_format="%Y-%m-%d"
        )

        temporary_path.replace(path)

        return str(path)

    # =====================================
    # LOAD LOCAL STOCK DATA
    # =====================================

    def load_stock_data(self, symbol):

        symbol = self.validate_symbol(symbol)

        path = self.get_file_path(symbol)

        if not path.exists():

            raise DatasetBuilderError(
                f"No local dataset for {symbol}"
            )

        df = pd.read_csv(path)

        if not set(
            self.REQUIRED_COLUMNS
        ).issubset(df.columns):

            raise DatasetBuilderError(
                "Invalid dataset columns"
            )

        if not df["symbol"].eq(symbol).all():

            raise DatasetBuilderError(
                "Dataset symbol mismatch"
            )

        # Reuse existing data validation

        cleaned = technical_service.prepare_data(
            df.to_dict(orient="records")
        )

        cleaned["symbol"] = symbol

        if len(cleaned) < self.config.MIN_RECORDS:

            raise DatasetBuilderError(
                "Insufficient local records"
            )

        return cleaned[
            self.REQUIRED_COLUMNS
        ].reset_index(drop=True)

    # =====================================
    # DATASET STATISTICS
    # =====================================

    @staticmethod
    def get_dataset_statistics(df):

        return {
            "symbol": str(
                df["symbol"].iloc[0]
            ),

            "total_records": len(df),

            "start_date": (
                df["date"].min()
                .strftime("%Y-%m-%d")
            ),

            "end_date": (
                df["date"].max()
                .strftime("%Y-%m-%d")
            ),

            "missing_values": int(
                df.isna().sum().sum()
            ),

            "duplicate_records": int(
                df.duplicated(
                    subset=["symbol", "date"]
                ).sum()
            ),

            "minimum_close": round(
                float(df["close"].min()), 4
            ),

            "maximum_close": round(
                float(df["close"].max()), 4
            ),

            "average_volume": round(
                float(df["volume"].mean()), 2
            )
        }

    # =====================================
    # SAVE METADATA
    # =====================================

    def save_metadata(self, metadata):

        path = (
            self.config.RAW_DATA_DIR
            / "dataset_metadata.json"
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
                metadata,
                file,
                indent=4,
                allow_nan=False
            )

        temporary_path.replace(path)

        return str(path)

    # =====================================
    # BUILD COMPLETE DATASET
    # =====================================

    def build_dataset(
        self,
        symbols=None,
        period=None
    ):

        if symbols is None:

            symbols = self.config.DEFAULT_SYMBOLS

        symbols = list(dict.fromkeys(
            self.validate_symbol(symbol)
            for symbol in symbols
        ))

        if not symbols:

            raise DatasetBuilderError(
                "No stock symbols supplied"
            )

        period = (
            period or self.config.DEFAULT_PERIOD
        )

        datasets = []
        successful = []
        failed = {}

        print("\n" + "=" * 55)
        print("FINSIGHT AI - DATASET GENERATION")
        print("=" * 55)

        print(f"Historical period: {period}")
        print(f"Requested stocks: {len(symbols)}")

        for index, symbol in enumerate(
            symbols, start=1
        ):

            print(
                f"\n[{index}/{len(symbols)}] "
                f"Downloading {symbol}..."
            )

            try:

                df = self.download_stock_data(
                    symbol,
                    period
                )

                path = self.save_stock_data(
                    df,
                    symbol
                )

                statistics = (
                    self.get_dataset_statistics(df)
                )

                statistics["file_path"] = path

                datasets.append(df)

                successful.append(statistics)

                print(
                    f"SUCCESS: {symbol} - "
                    f"{len(df)} records"
                )

            except Exception as error:

                failed[symbol] = str(error)

                logger.exception(
                    "Dataset generation failed: %s",
                    symbol
                )

                print(
                    f"FAILED: {symbol} - {error}"
                )

            if index < len(symbols):

                time.sleep(self.REQUEST_DELAY)

        if not datasets:

            raise DatasetBuilderError(
                "No datasets generated successfully"
            )

        combined = pd.concat(
            datasets,
            ignore_index=True
        )

        combined = (
            combined.drop_duplicates(
                subset=["symbol", "date"]
            )
            .sort_values(["symbol", "date"])
            .reset_index(drop=True)
        )

        combined_path = (
            self.config.RAW_DATA_DIR
            / "combined_historical_data.csv"
        )

        temporary_path = combined_path.with_suffix(
            ".csv.tmp"
        )

        combined.to_csv(
            temporary_path,
            index=False,
            date_format="%Y-%m-%d"
        )

        temporary_path.replace(combined_path)

        metadata = {

            "status": (
                "complete"
                if not failed
                else "partial"
            ),

            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "source": "Yahoo Finance",

            "period": period,

            "requested_stocks": len(symbols),

            "successful_stocks": len(successful),

            "failed_stocks": len(failed),

            "total_records": len(combined),

            "columns": list(combined.columns),

            "start_date": (
                combined["date"].min()
                .strftime("%Y-%m-%d")
            ),

            "end_date": (
                combined["date"].max()
                .strftime("%Y-%m-%d")
            ),

            "missing_values": int(
                combined.isna().sum().sum()
            ),

            "duplicate_records": int(
                combined.duplicated(
                    subset=["symbol", "date"]
                ).sum()
            ),

            "combined_dataset": str(
                combined_path
            ),

            "stock_statistics": successful,

            "errors": failed
        }

        self.save_metadata(metadata)

        print("\n" + "=" * 55)
        print("DATASET GENERATION FINISHED")
        print("=" * 55)

        print(
            f"Successful stocks: "
            f"{len(successful)}/{len(symbols)}"
        )

        print(f"Failed stocks: {len(failed)}")

        print(f"Total records: {len(combined)}")

        print(
            f"Missing values: "
            f"{metadata['missing_values']}"
        )

        print(
            f"Duplicate records: "
            f"{metadata['duplicate_records']}"
        )

        print(f"Dataset saved: {combined_path}")

        return combined, metadata

    # =====================================
    # LOAD COMBINED DATASET
    # =====================================

    def load_combined_dataset(self):

        path = (
            self.config.RAW_DATA_DIR
            / "combined_historical_data.csv"
        )

        if not path.exists():

            raise DatasetBuilderError(
                "Combined dataset not found. "
                "Run dataset generation first."
            )

        df = pd.read_csv(
            path,
            parse_dates=["date"]
        )

        if not set(
            self.REQUIRED_COLUMNS
        ).issubset(df.columns):

            raise DatasetBuilderError(
                "Invalid combined dataset"
            )

        return (
            df.sort_values(["symbol", "date"])
            .reset_index(drop=True)
        )


dataset_builder = DatasetBuilder()


if __name__ == "__main__":

    dataset, metadata = (
        dataset_builder.build_dataset()
    )

    print("\nDATASET PREVIEW:\n")

    print(dataset.head(10).to_string(index=False))

    print("\nDATASET SHAPE:", dataset.shape)

    print("\nSTATUS:", metadata["status"])
