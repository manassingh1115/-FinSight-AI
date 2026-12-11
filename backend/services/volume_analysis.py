
import numpy as np
import pandas as pd

from backend.services.technical_analysis import (
    TechnicalAnalysisService,
    TechnicalAnalysisError
)


class VolumeAnalysisService(TechnicalAnalysisService):

    VOLUME_COLUMNS = [
        "obv",
        "obv_sma_20",
        "rolling_vwap_20",
        "volume_sma_20",
        "volume_sma_50",
        "relative_volume",
        "volume_change_percent",
        "mfi_14",
        "cmf_20"
    ]

    # =====================================
    # ON-BALANCE VOLUME
    # =====================================

    def calculate_obv(self, close, volume):

        direction = np.sign(
            close.diff()
        ).fillna(0)

        signed_volume = direction * volume

        return signed_volume.cumsum()

    # =====================================
    # ROLLING VWAP
    # =====================================

    def calculate_vwap(
        self, high, low, close,
        volume, window=20
    ):

        if window <= 0:
            raise TechnicalAnalysisError(
                "VWAP window must be positive"
            )

        typical_price = (
            high + low + close
        ) / 3

        price_volume = typical_price * volume

        rolling_price_volume = (
            price_volume.rolling(
                window=window,
                min_periods=window
            ).sum()
        )

        rolling_volume = volume.rolling(
            window=window,
            min_periods=window
        ).sum()

        return (
            rolling_price_volume
            / rolling_volume.replace(0, np.nan)
        )

    # =====================================
    # RELATIVE VOLUME
    # =====================================

    def calculate_relative_volume(
        self, volume, window=20
    ):

        if window <= 0:
            raise TechnicalAnalysisError(
                "Volume window must be positive"
            )

        average_volume = volume.shift(1).rolling(
            window=window,
            min_periods=window
        ).mean()

        return (
            volume
            / average_volume.replace(0, np.nan)
        )

    # =====================================
    # MONEY FLOW INDEX
    # =====================================

    def calculate_mfi(
        self, high, low, close,
        volume, period=14
    ):

        if period <= 0:
            raise TechnicalAnalysisError(
                "MFI period must be positive"
            )

        typical_price = (
            high + low + close
        ) / 3

        raw_money_flow = typical_price * volume

        price_change = typical_price.diff()

        positive_flow = raw_money_flow.where(
            price_change > 0, 0.0
        )

        negative_flow = raw_money_flow.where(
            price_change < 0, 0.0
        )

        positive_flow = positive_flow.where(
            price_change.notna()
        )

        negative_flow = negative_flow.where(
            price_change.notna()
        )

        positive_sum = positive_flow.rolling(
            window=period,
            min_periods=period
        ).sum()

        negative_sum = negative_flow.rolling(
            window=period,
            min_periods=period
        ).sum()

        money_ratio = (
            positive_sum
            / negative_sum.replace(0, np.nan)
        )

        mfi = 100 - (
            100 / (1 + money_ratio)
        )

        mfi = mfi.mask(
            (negative_sum == 0)
            & (positive_sum > 0),
            100.0
        )

        mfi = mfi.mask(
            (positive_sum == 0)
            & (negative_sum > 0),
            0.0
        )

        mfi = mfi.mask(
            (positive_sum == 0)
            & (negative_sum == 0),
            50.0
        )

        return mfi.clip(0, 100)

    # =====================================
    # CHAIKIN MONEY FLOW
    # =====================================

    def calculate_cmf(
        self, high, low, close,
        volume, period=20
    ):

        if period <= 0:
            raise TechnicalAnalysisError(
                "CMF period must be positive"
            )

        price_range = high - low

        multiplier = (
            (close - low) - (high - close)
        ) / price_range.replace(0, np.nan)

        multiplier = multiplier.mask(
            price_range == 0, 0.0
        )

        money_flow_volume = multiplier * volume

        rolling_money_flow = (
            money_flow_volume.rolling(
                window=period,
                min_periods=period
            ).sum()
        )

        rolling_volume = volume.rolling(
            window=period,
            min_periods=period
        ).sum()

        cmf = (
            rolling_money_flow
            / rolling_volume.replace(0, np.nan)
        )

        return cmf.clip(-1, 1)

    # =====================================
    # VOLUME INDICATOR ENGINE
    # =====================================

    def add_volume_indicators(self, df):

        df = df.copy()

        close = df["close"]
        high = df["high"]
        low = df["low"]
        volume = df["volume"]

        # On-Balance Volume
        df["obv"] = self.calculate_obv(
            close, volume
        )

        df["obv_sma_20"] = self.calculate_sma(
            df["obv"], 20
        )

        # Rolling VWAP
        df["rolling_vwap_20"] = (
            self.calculate_vwap(
                high, low, close,
                volume, window=20
            )
        )

        # Volume moving averages
        df["volume_sma_20"] = (
            self.calculate_sma(volume, 20)
        )

        df["volume_sma_50"] = (
            self.calculate_sma(volume, 50)
        )

        # Relative volume
        df["relative_volume"] = (
            self.calculate_relative_volume(
                volume, window=20
            )
        )

        # Daily volume change
        previous_volume = volume.shift(1)

        df["volume_change_percent"] = (
            (volume - previous_volume)
            / previous_volume.replace(0, np.nan)
        ) * 100

        # Money Flow Index
        df["mfi_14"] = self.calculate_mfi(
            high, low, close,
            volume, period=14
        )

        # Chaikin Money Flow
        df["cmf_20"] = self.calculate_cmf(
            high, low, close,
            volume, period=20
        )

        return df

    # =====================================
    # VOLUME DATAFRAME
    # =====================================

    def get_volume_dataframe(
        self, symbol, period="1y"
    ):

        df = self.get_historical_dataframe(
            symbol, period
        )

        return self.add_volume_indicators(df)

    # =====================================
    # RELATIVE VOLUME INTERPRETATION
    # =====================================

    @staticmethod
    def interpret_relative_volume(value):

        if value is None:
            return "insufficient_data"

        if value >= 2:
            return "unusually_high_volume"

        if value >= 1.5:
            return "high_volume"

        if value < 0.5:
            return "very_low_volume"

        if value < 0.8:
            return "low_volume"

        return "normal_volume"

    # =====================================
    # MFI INTERPRETATION
    # =====================================

    @staticmethod
    def interpret_mfi(value):

        if value is None:
            return "insufficient_data"

        if value > 80:
            return "overbought"

        if value < 20:
            return "oversold"

        if value > 50:
            return "positive_money_flow"

        if value < 50:
            return "negative_money_flow"

        return "neutral"

    # =====================================
    # CMF INTERPRETATION
    # =====================================

    @staticmethod
    def interpret_cmf(value):

        if value is None:
            return "insufficient_data"

        if value > 0.05:
            return "accumulation"

        if value < -0.05:
            return "distribution"

        return "neutral"

    # =====================================
    # VOLUME SUMMARY HELPER
    # =====================================

    def add_volume_status(self, result):

        result["volume_status"] = (
            self.interpret_relative_volume(
                result["relative_volume"]
            )
        )

        result["mfi_status"] = self.interpret_mfi(
            result["mfi_14"]
        )

        result["cmf_status"] = self.interpret_cmf(
            result["cmf_20"]
        )

        return result

    # =====================================
    # VOLUME SUMMARY
    # =====================================

    def get_volume_summary(
        self, symbol, period="1y"
    ):

        df = self.get_volume_dataframe(
            symbol, period
        )

        result = self.build_summary(
            df, symbol, period,
            self.VOLUME_COLUMNS
        )

        result["volume"] = int(
            df["volume"].iloc[-1]
        )

        return self.add_volume_status(result)

    # =====================================
    # COMPLETE TECHNICAL DATAFRAME
    # =====================================

    def get_technical_dataframe(
        self, symbol, period="1y"
    ):

        df = super().get_technical_dataframe(
            symbol, period
        )

        return self.add_volume_indicators(df)

    # =====================================
    # COMPLETE TECHNICAL SUMMARY
    # =====================================

    def get_technical_summary(
        self, symbol, period="1y"
    ):

        df = self.get_technical_dataframe(
            symbol, period
        )

        result = self.build_summary(
            df, symbol, period,
            self.TREND_COLUMNS
            + self.MOMENTUM_COLUMNS
            + self.VOLATILITY_COLUMNS
            + self.VOLUME_COLUMNS
        )

        result["volume"] = int(
            df["volume"].iloc[-1]
        )

        result["rsi_status"] = self.interpret_rsi(
            result["rsi_14"]
        )

        result["stochastic_status"] = (
            self.interpret_stochastic(
                result["stochastic_k"]
            )
        )

        result["bollinger_status"] = (
            self.interpret_bollinger(
                result["close"],
                result["bb_upper"],
                result["bb_lower"]
            )
        )

        return self.add_volume_status(result)


volume_service = VolumeAnalysisService()
