
import numpy as np
import pandas as pd

from backend.services.technical_analysis import (
    TechnicalAnalysisError
)

from backend.services.volume_analysis import (
    VolumeAnalysisService
)


class AdvancedTrendAnalysisService(VolumeAnalysisService):

    ADVANCED_COLUMNS = [
        "plus_dm",
        "minus_dm",
        "plus_di",
        "minus_di",
        "dx",
        "adx_14",
        "support_20",
        "resistance_20",
        "donchian_upper",
        "donchian_lower",
        "donchian_middle",
        "donchian_width_percent",
        "distance_from_support",
        "distance_from_resistance",
        "breakout_up",
        "breakout_down"
    ]

    # =====================================
    # DIRECTIONAL MOVEMENT
    # =====================================

    def calculate_directional_movement(
        self, high, low
    ):

        upward_move = high.diff()
        downward_move = -low.diff()

        plus_dm = upward_move.where(
            (upward_move > downward_move)
            & (upward_move > 0),
            0.0
        )

        minus_dm = downward_move.where(
            (downward_move > upward_move)
            & (downward_move > 0),
            0.0
        )

        plus_dm = plus_dm.where(
            upward_move.notna()
        )

        minus_dm = minus_dm.where(
            downward_move.notna()
        )

        return plus_dm, minus_dm

    # =====================================
    # AVERAGE DIRECTIONAL INDEX
    # =====================================

    def calculate_adx(
        self, high, low, close, period=14
    ):

        if period <= 0:
            raise TechnicalAnalysisError(
                "ADX period must be positive"
            )

        plus_dm, minus_dm = (
            self.calculate_directional_movement(
                high, low
            )
        )

        true_range = self.calculate_true_range(
            high, low, close
        )

        # Align True Range with directional changes.
        true_range = true_range.where(
            close.shift(1).notna()
        )

        atr = self.wilder_smoothing(
            true_range, period
        )

        smoothed_plus_dm = self.wilder_smoothing(
            plus_dm, period
        )

        smoothed_minus_dm = self.wilder_smoothing(
            minus_dm, period
        )

        plus_di = (
            100 * smoothed_plus_dm
            / atr.replace(0, np.nan)
        )

        minus_di = (
            100 * smoothed_minus_dm
            / atr.replace(0, np.nan)
        )

        # Flat market convention.
        plus_di = plus_di.mask(
            atr == 0, 0.0
        )

        minus_di = minus_di.mask(
            atr == 0, 0.0
        )

        di_sum = plus_di + minus_di

        dx = (
            100 * (plus_di - minus_di).abs()
            / di_sum.replace(0, np.nan)
        )

        dx = dx.mask(
            di_sum == 0, 0.0
        )

        adx = self.wilder_smoothing(
            dx, period
        )

        return (
            plus_di.clip(0, 100),
            minus_di.clip(0, 100),
            dx.clip(0, 100),
            adx.clip(0, 100)
        )

    # =====================================
    # SUPPORT AND RESISTANCE
    # =====================================

    def calculate_support_resistance(
        self, high, low, window=20
    ):

        if window <= 0:
            raise TechnicalAnalysisError(
                "Window must be positive"
            )

        support = low.shift(1).rolling(
            window=window,
            min_periods=window
        ).min()

        resistance = high.shift(1).rolling(
            window=window,
            min_periods=window
        ).max()

        return support, resistance

    # =====================================
    # DONCHIAN CHANNELS
    # =====================================

    def calculate_donchian_channels(
        self, high, low, window=20
    ):

        if window <= 0:
            raise TechnicalAnalysisError(
                "Donchian window must be positive"
            )

        upper = high.rolling(
            window=window,
            min_periods=window
        ).max()

        lower = low.rolling(
            window=window,
            min_periods=window
        ).min()

        middle = (upper + lower) / 2

        return upper, lower, middle

    # =====================================
    # BREAKOUT DETECTION
    # =====================================

    def calculate_breakouts(
        self, close, support, resistance
    ):

        breakout_up = (
            close > resistance
        ).astype(float)

        breakout_down = (
            close < support
        ).astype(float)

        breakout_up = breakout_up.where(
            resistance.notna()
        )

        breakout_down = breakout_down.where(
            support.notna()
        )

        return breakout_up, breakout_down

    # =====================================
    # ADVANCED INDICATOR ENGINE
    # =====================================

    def add_advanced_indicators(self, df):

        df = df.copy()

        high = df["high"]
        low = df["low"]
        close = df["close"]

        # Directional movement
        (
            df["plus_dm"],
            df["minus_dm"]
        ) = self.calculate_directional_movement(
            high, low
        )

        # ADX and directional indicators
        (
            df["plus_di"],
            df["minus_di"],
            df["dx"],
            df["adx_14"]
        ) = self.calculate_adx(
            high, low, close, period=14
        )

        # Previous 20-session boundaries
        (
            df["support_20"],
            df["resistance_20"]
        ) = self.calculate_support_resistance(
            high, low, window=20
        )

        # Donchian Channels
        (
            df["donchian_upper"],
            df["donchian_lower"],
            df["donchian_middle"]
        ) = self.calculate_donchian_channels(
            high, low, window=20
        )

        df["donchian_width_percent"] = (
            (
                df["donchian_upper"]
                - df["donchian_lower"]
            )
            / df["donchian_middle"].replace(
                0, np.nan
            )
        ) * 100

        # Percentage distance above support
        df["distance_from_support"] = (
            (close - df["support_20"])
            / df["support_20"].replace(
                0, np.nan
            )
        ) * 100

        # Percentage distance below resistance
        df["distance_from_resistance"] = (
            (df["resistance_20"] - close)
            / df["resistance_20"].replace(
                0, np.nan
            )
        ) * 100

        # Breakout detection
        (
            df["breakout_up"],
            df["breakout_down"]
        ) = self.calculate_breakouts(
            close,
            df["support_20"],
            df["resistance_20"]
        )

        return df

    # =====================================
    # TREND STRENGTH CLASSIFICATION
    # =====================================

    @staticmethod
    def interpret_adx(value):

        if value is None:
            return "insufficient_data"

        if value < 20:
            return "weak_trend"

        if value < 25:
            return "developing_trend"

        if value < 50:
            return "strong_trend"

        if value < 75:
            return "very_strong_trend"

        return "extremely_strong_trend"

    # =====================================
    # TREND DIRECTION
    # =====================================

    @staticmethod
    def interpret_direction(
        plus_di, minus_di, adx
    ):

        if any(
            value is None
            for value in [plus_di, minus_di, adx]
        ):
            return "insufficient_data"

        if adx < 20:
            return "weak_or_sideways"

        if plus_di > minus_di:
            return "bullish"

        if minus_di > plus_di:
            return "bearish"

        return "neutral"

    # =====================================
    # BREAKOUT INTERPRETATION
    # =====================================

    @staticmethod
    def interpret_breakout(up, down):

        if up is None or down is None:
            return "insufficient_data"

        if up == 1:
            return "bullish_breakout"

        if down == 1:
            return "bearish_breakout"

        return "within_previous_range"

    # =====================================
    # ADVANCED DATAFRAME
    # =====================================

    def get_advanced_dataframe(
        self, symbol, period="1y"
    ):

        df = self.get_historical_dataframe(
            symbol, period
        )

        return self.add_advanced_indicators(df)

    # =====================================
    # ADVANCED STATUS HELPER
    # =====================================

    def add_advanced_status(self, result):

        result["trend_strength"] = (
            self.interpret_adx(
                result["adx_14"]
            )
        )

        result["trend_direction"] = (
            self.interpret_direction(
                result["plus_di"],
                result["minus_di"],
                result["adx_14"]
            )
        )

        result["breakout_status"] = (
            self.interpret_breakout(
                result["breakout_up"],
                result["breakout_down"]
            )
        )

        return result

    # =====================================
    # ADVANCED SUMMARY
    # =====================================

    def get_advanced_summary(
        self, symbol, period="1y"
    ):

        df = self.get_advanced_dataframe(
            symbol, period
        )

        result = self.build_summary(
            df, symbol, period,
            self.ADVANCED_COLUMNS
        )

        return self.add_advanced_status(result)

    # =====================================
    # COMPLETE TECHNICAL DATAFRAME
    # =====================================

    def get_technical_dataframe(
        self, symbol, period="1y"
    ):

        df = super().get_technical_dataframe(
            symbol, period
        )

        return self.add_advanced_indicators(df)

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
            + self.ADVANCED_COLUMNS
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

        result = self.add_volume_status(result)

        return self.add_advanced_status(result)


advanced_service = AdvancedTrendAnalysisService()
