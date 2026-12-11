
import numpy as np
import pandas as pd

from backend.services.market_data import market_service


class TechnicalAnalysisError(Exception):
    pass


class TechnicalAnalysisService:

    REQUIRED_COLUMNS = [
        "date", "open", "high",
        "low", "close", "volume"
    ]

    TREND_COLUMNS = [
        "sma_20", "sma_50", "sma_200",
        "ema_12", "ema_20", "ema_26", "ema_50",
        "macd", "macd_signal", "macd_histogram"
    ]

    MOMENTUM_COLUMNS = [
        "rsi_14",
        "stochastic_k",
        "stochastic_d"
    ]

    VOLATILITY_COLUMNS = [
        "bb_middle",
        "bb_upper",
        "bb_lower",
        "bb_bandwidth",
        "bb_percent_b",
        "true_range",
        "atr_14",
        "normalized_atr",
        "historical_volatility_20"
    ]

    # =====================================
    # DATA PREPROCESSING
    # =====================================

    def prepare_data(self, records):

        if not records:
            raise TechnicalAnalysisError(
                "No historical data available"
            )

        df = pd.DataFrame(records)

        missing_columns = [
            column for column in self.REQUIRED_COLUMNS
            if column not in df.columns
        ]

        if missing_columns:
            raise TechnicalAnalysisError(
                f"Missing columns: {missing_columns}"
            )

        df["date"] = pd.to_datetime(
            df["date"], errors="coerce"
        )

        numeric_columns = [
            "open", "high", "low", "close", "volume"
        ]

        for column in numeric_columns:
            df[column] = pd.to_numeric(
                df[column], errors="coerce"
            )

        df = df.replace(
            [np.inf, -np.inf], np.nan
        )

        df = df.dropna(
            subset=self.REQUIRED_COLUMNS
        )

        df = df.drop_duplicates(
            subset=["date"], keep="last"
        )

        df = df[
            (df["open"] > 0)
            & (df["high"] > 0)
            & (df["low"] > 0)
            & (df["close"] > 0)
            & (df["volume"] >= 0)
            & (df["high"] >= df["low"])
            & (df["high"] >= df["open"])
            & (df["high"] >= df["close"])
            & (df["low"] <= df["open"])
            & (df["low"] <= df["close"])
        ]

        df = df.sort_values("date")
        df = df.reset_index(drop=True)

        if df.empty:
            raise TechnicalAnalysisError(
                "No valid financial records remain"
            )

        df["daily_return"] = (
            df["close"].pct_change() * 100
        )

        df["price_range"] = (
            df["high"] - df["low"]
        )

        df["typical_price"] = (
            df["high"] + df["low"] + df["close"]
        ) / 3

        return df

    def get_historical_dataframe(
        self, symbol, period="1y"
    ):

        symbol = symbol.strip().upper()

        if not symbol:
            raise TechnicalAnalysisError(
                "Stock symbol cannot be empty"
            )

        history = market_service.get_history(
            symbol, period
        )

        if isinstance(history, dict):
            records = history.get("data", [])

        elif isinstance(history, list):
            records = history

        else:
            raise TechnicalAnalysisError(
                "Unexpected historical data format"
            )

        return self.prepare_data(records)

    def get_data_summary(
        self, symbol, period="1y"
    ):

        df = self.get_historical_dataframe(
            symbol, period
        )

        first_price = float(df["close"].iloc[0])
        last_price = float(df["close"].iloc[-1])

        total_return = (
            (last_price - first_price)
            / first_price
        ) * 100

        return {
            "symbol": symbol.strip().upper(),
            "period": period,
            "total_records": len(df),
            "start_date": df["date"].iloc[0].strftime(
                "%Y-%m-%d"
            ),
            "end_date": df["date"].iloc[-1].strftime(
                "%Y-%m-%d"
            ),
            "first_close": round(first_price, 4),
            "latest_close": round(last_price, 4),
            "highest_price": round(
                float(df["high"].max()), 4
            ),
            "lowest_price": round(
                float(df["low"].min()), 4
            ),
            "average_volume": round(
                float(df["volume"].mean()), 2
            ),
            "price_return_percent": round(
                total_return, 4
            )
        }

    # =====================================
    # TREND INDICATORS
    # =====================================

    def calculate_sma(self, series, window):

        if window <= 0:
            raise TechnicalAnalysisError(
                "SMA window must be positive"
            )

        return series.rolling(
            window=window,
            min_periods=window
        ).mean()

    def calculate_ema(self, series, span):

        if span <= 0:
            raise TechnicalAnalysisError(
                "EMA span must be positive"
            )

        return series.ewm(
            span=span,
            adjust=False,
            min_periods=span
        ).mean()

    def calculate_macd(
        self, series, fast=12, slow=26, signal=9
    ):

        if not (0 < fast < slow and signal > 0):
            raise TechnicalAnalysisError(
                "Invalid MACD parameters"
            )

        fast_ema = self.calculate_ema(series, fast)
        slow_ema = self.calculate_ema(series, slow)

        macd_line = fast_ema - slow_ema

        signal_line = self.calculate_ema(
            macd_line, signal
        )

        histogram = macd_line - signal_line

        return macd_line, signal_line, histogram

    def add_trend_indicators(self, df):

        df = df.copy()
        close = df["close"]

        for window in [20, 50, 200]:
            df[f"sma_{window}"] = self.calculate_sma(
                close, window
            )

        for span in [12, 20, 26, 50]:
            df[f"ema_{span}"] = self.calculate_ema(
                close, span
            )

        (
            df["macd"],
            df["macd_signal"],
            df["macd_histogram"]
        ) = self.calculate_macd(close)

        return df

    def get_trend_dataframe(
        self, symbol, period="1y"
    ):

        df = self.get_historical_dataframe(
            symbol, period
        )

        return self.add_trend_indicators(df)

    # =====================================
    # WILDER'S SMOOTHING
    # =====================================

    def wilder_smoothing(self, series, period):

        if period <= 0:
            raise TechnicalAnalysisError(
                "Smoothing period must be positive"
            )

        values = series.to_numpy(dtype=float)

        result = np.full(
            len(values), np.nan, dtype=float
        )

        count = 0
        total = 0.0
        previous = np.nan

        for i, value in enumerate(values):

            if not np.isfinite(value):
                count = 0
                total = 0.0
                previous = np.nan
                continue

            if count < period:

                total += value
                count += 1

                if count == period:
                    previous = total / period
                    result[i] = previous

            else:

                previous = (
                    previous * (period - 1)
                    + value
                ) / period

                result[i] = previous

        return pd.Series(
            result, index=series.index
        )

    # =====================================
    # MOMENTUM INDICATORS
    # =====================================

    def calculate_rsi(self, series, period=14):

        if period <= 0:
            raise TechnicalAnalysisError(
                "RSI period must be positive"
            )

        delta = series.diff()

        gains = delta.clip(lower=0)
        losses = -delta.clip(upper=0)

        average_gain = self.wilder_smoothing(
            gains, period
        )

        average_loss = self.wilder_smoothing(
            losses, period
        )

        rs = average_gain / average_loss.replace(
            0, np.nan
        )

        rsi = 100 - (100 / (1 + rs))

        rsi = rsi.mask(
            (average_loss == 0)
            & (average_gain > 0),
            100.0
        )

        rsi = rsi.mask(
            (average_gain == 0)
            & (average_loss > 0),
            0.0
        )

        rsi = rsi.mask(
            (average_gain == 0)
            & (average_loss == 0),
            50.0
        )

        return rsi.clip(0, 100)

    def calculate_stochastic(
        self, high, low, close,
        k_period=14, d_period=3
    ):

        if k_period <= 0 or d_period <= 0:
            raise TechnicalAnalysisError(
                "Stochastic periods must be positive"
            )

        lowest_low = low.rolling(
            window=k_period,
            min_periods=k_period
        ).min()

        highest_high = high.rolling(
            window=k_period,
            min_periods=k_period
        ).max()

        price_range = highest_high - lowest_low

        stochastic_k = (
            100 * (close - lowest_low)
            / price_range.replace(0, np.nan)
        )

        stochastic_k = stochastic_k.clip(0, 100)

        stochastic_d = stochastic_k.rolling(
            window=d_period,
            min_periods=d_period
        ).mean()

        return stochastic_k, stochastic_d

    def add_momentum_indicators(self, df):

        df = df.copy()

        df["rsi_14"] = self.calculate_rsi(
            df["close"], 14
        )

        (
            df["stochastic_k"],
            df["stochastic_d"]
        ) = self.calculate_stochastic(
            df["high"],
            df["low"],
            df["close"]
        )

        return df

    def get_momentum_dataframe(
        self, symbol, period="1y"
    ):

        df = self.get_historical_dataframe(
            symbol, period
        )

        return self.add_momentum_indicators(df)

    # =====================================
    # BOLLINGER BANDS
    # =====================================

    def calculate_bollinger_bands(
        self, series, window=20, num_std=2
    ):

        if window <= 0 or num_std <= 0:
            raise TechnicalAnalysisError(
                "Invalid Bollinger Band parameters"
            )

        middle = self.calculate_sma(
            series, window
        )

        std = series.rolling(
            window=window,
            min_periods=window
        ).std(ddof=0)

        upper = middle + num_std * std
        lower = middle - num_std * std

        return middle, upper, lower

    # =====================================
    # TRUE RANGE
    # =====================================

    def calculate_true_range(
        self, high, low, close
    ):

        previous_close = close.shift(1)

        ranges = pd.concat(
            [
                high - low,
                (high - previous_close).abs(),
                (low - previous_close).abs()
            ],
            axis=1
        )

        return ranges.max(axis=1)

    # =====================================
    # AVERAGE TRUE RANGE
    # =====================================

    def calculate_atr(
        self, high, low, close, period=14
    ):

        if period <= 0:
            raise TechnicalAnalysisError(
                "ATR period must be positive"
            )

        true_range = self.calculate_true_range(
            high, low, close
        )

        return self.wilder_smoothing(
            true_range, period
        )

    # =====================================
    # HISTORICAL VOLATILITY
    # =====================================

    def calculate_historical_volatility(
        self, series, window=20,
        trading_days=252
    ):

        if window < 2 or trading_days <= 0:
            raise TechnicalAnalysisError(
                "Invalid volatility parameters"
            )

        valid_prices = series.where(series > 0)

        log_returns = np.log(
            valid_prices / valid_prices.shift(1)
        )

        daily_volatility = log_returns.rolling(
            window=window,
            min_periods=window
        ).std(ddof=1)

        annualized_volatility = (
            daily_volatility
            * np.sqrt(trading_days)
            * 100
        )

        return annualized_volatility

    # =====================================
    # VOLATILITY INDICATOR ENGINE
    # =====================================

    def add_volatility_indicators(self, df):

        df = df.copy()

        close = df["close"]
        high = df["high"]
        low = df["low"]

        (
            df["bb_middle"],
            df["bb_upper"],
            df["bb_lower"]
        ) = self.calculate_bollinger_bands(
            close, window=20, num_std=2
        )

        band_range = (
            df["bb_upper"] - df["bb_lower"]
        )

        df["bb_bandwidth"] = (
            band_range
            / df["bb_middle"].replace(0, np.nan)
        ) * 100

        df["bb_percent_b"] = (
            (close - df["bb_lower"])
            / band_range.replace(0, np.nan)
        )

        df["true_range"] = (
            self.calculate_true_range(
                high, low, close
            )
        )

        df["atr_14"] = self.wilder_smoothing(
            df["true_range"], 14
        )

        df["normalized_atr"] = (
            df["atr_14"]
            / close.replace(0, np.nan)
        ) * 100

        df["historical_volatility_20"] = (
            self.calculate_historical_volatility(
                close, window=20
            )
        )

        return df

    def get_volatility_dataframe(
        self, symbol, period="1y"
    ):

        df = self.get_historical_dataframe(
            symbol, period
        )

        return self.add_volatility_indicators(df)

    # =====================================
    # COMBINED TECHNICAL ANALYSIS
    # =====================================

    def get_technical_dataframe(
        self, symbol, period="1y"
    ):

        df = self.get_historical_dataframe(
            symbol, period
        )

        df = self.add_trend_indicators(df)
        df = self.add_momentum_indicators(df)
        df = self.add_volatility_indicators(df)

        return df

    # =====================================
    # SAFE JSON SERIALIZATION
    # =====================================

    @staticmethod
    def safe_number(value):

        if pd.isna(value):
            return None

        value = float(value)

        if not np.isfinite(value):
            return None

        return round(value, 4)

    def build_summary(
        self, df, symbol, period, indicators
    ):

        latest = df.iloc[-1]

        result = {
            "symbol": symbol.strip().upper(),
            "period": period,
            "date": latest["date"].strftime(
                "%Y-%m-%d"
            ),
            "total_records": len(df),
            "close": self.safe_number(
                latest["close"]
            )
        }

        for indicator in indicators:

            result[indicator] = self.safe_number(
                latest[indicator]
            )

        return result

    # =====================================
    # INDICATOR INTERPRETATION
    # =====================================

    @staticmethod
    def interpret_rsi(value):

        if value is None:
            return "insufficient_data"

        if value > 70:
            return "overbought"

        if value < 30:
            return "oversold"

        if value > 50:
            return "positive_momentum"

        if value < 50:
            return "negative_momentum"

        return "neutral"

    @staticmethod
    def interpret_stochastic(value):

        if value is None:
            return "insufficient_data"

        if value > 80:
            return "overbought"

        if value < 20:
            return "oversold"

        return "neutral"

    @staticmethod
    def interpret_bollinger(
        close, upper, lower
    ):

        if any(
            value is None
            for value in [close, upper, lower]
        ):
            return "insufficient_data"

        if close > upper:
            return "above_upper_band"

        if close < lower:
            return "below_lower_band"

        return "within_bands"

    # =====================================
    # TREND SUMMARY
    # =====================================

    def get_trend_summary(
        self, symbol, period="1y"
    ):

        df = self.get_trend_dataframe(
            symbol, period
        )

        return self.build_summary(
            df, symbol, period,
            self.TREND_COLUMNS
        )

    # =====================================
    # MOMENTUM SUMMARY
    # =====================================

    def get_momentum_summary(
        self, symbol, period="1y"
    ):

        df = self.get_momentum_dataframe(
            symbol, period
        )

        result = self.build_summary(
            df, symbol, period,
            self.MOMENTUM_COLUMNS
        )

        result["rsi_status"] = self.interpret_rsi(
            result["rsi_14"]
        )

        result["stochastic_status"] = (
            self.interpret_stochastic(
                result["stochastic_k"]
            )
        )

        return result

    # =====================================
    # VOLATILITY SUMMARY
    # =====================================

    def get_volatility_summary(
        self, symbol, period="1y"
    ):

        df = self.get_volatility_dataframe(
            symbol, period
        )

        result = self.build_summary(
            df, symbol, period,
            self.VOLATILITY_COLUMNS
        )

        result["bollinger_status"] = (
            self.interpret_bollinger(
                result["close"],
                result["bb_upper"],
                result["bb_lower"]
            )
        )

        return result

    # =====================================
    # COMBINED TECHNICAL SUMMARY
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

        return result


technical_service = TechnicalAnalysisService()
