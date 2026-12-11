
import math

from backend.services.advanced_trend_analysis import (
    advanced_service
)


class SignalAnalysisService:

    WEIGHTS = {
        "trend": 0.35,
        "momentum": 0.25,
        "volume": 0.20,
        "market_structure": 0.20
    }

    MIN_COVERAGE = 0.60

    # =====================================
    # UTILITY FUNCTIONS
    # =====================================

    @staticmethod
    def get_number(data, key):

        value = data.get(key)

        if value is None:
            return None

        try:
            value = float(value)

            if math.isfinite(value):
                return value

        except (TypeError, ValueError):
            pass

        return None

    @staticmethod
    def compare(first, second):

        if first is None or second is None:
            return None

        if first > second:
            return 1

        if first < second:
            return -1

        return 0

    @staticmethod
    def threshold(value, lower, upper):

        if value is None:
            return None

        if value > upper:
            return 1

        if value < lower:
            return -1

        return 0

    @staticmethod
    def add_vote(votes, name, value):

        votes.append({
            "indicator": name,
            "vote": value
        })

    # =====================================
    # CATEGORY SCORE CALCULATION
    # =====================================

    def build_category(self, votes):

        available = [
            item["vote"]
            for item in votes
            if item["vote"] is not None
        ]

        total = len(votes)
        count = len(available)

        score = None

        if count:
            score = round(
                sum(available) / count * 100,
                4
            )

        return {
            "score": score,
            "available_indicators": count,
            "total_indicators": total,
            "coverage_percent": round(
                count / total * 100, 2
            ) if total else 0,
            "bullish_votes": available.count(1),
            "bearish_votes": available.count(-1),
            "neutral_votes": available.count(0),
            "indicators": votes
        }

    # =====================================
    # TREND ANALYSIS
    # =====================================

    def calculate_trend_score(self, data):

        votes = []
        n = self.get_number

        close = n(data, "close")

        self.add_vote(
            votes,
            "Price versus SMA 20",
            self.compare(
                close, n(data, "sma_20")
            )
        )

        self.add_vote(
            votes,
            "Price versus SMA 50",
            self.compare(
                close, n(data, "sma_50")
            )
        )

        self.add_vote(
            votes,
            "Price versus SMA 200",
            self.compare(
                close, n(data, "sma_200")
            )
        )

        self.add_vote(
            votes,
            "SMA 50 versus SMA 200",
            self.compare(
                n(data, "sma_50"),
                n(data, "sma_200")
            )
        )

        self.add_vote(
            votes,
            "EMA 12 versus EMA 26",
            self.compare(
                n(data, "ema_12"),
                n(data, "ema_26")
            )
        )

        self.add_vote(
            votes,
            "MACD histogram",
            self.compare(
                n(data, "macd_histogram"),
                0
            )
        )

        adx = n(data, "adx_14")
        plus_di = n(data, "plus_di")
        minus_di = n(data, "minus_di")

        directional_vote = None

        if (
            adx is not None
            and plus_di is not None
            and minus_di is not None
        ):

            if adx < 20:
                directional_vote = 0

            else:
                directional_vote = self.compare(
                    plus_di, minus_di
                )

        self.add_vote(
            votes,
            "ADX directional confirmation",
            directional_vote
        )

        return self.build_category(votes)

    # =====================================
    # MOMENTUM ANALYSIS
    # =====================================

    def calculate_momentum_score(self, data):

        votes = []
        n = self.get_number

        self.add_vote(
            votes,
            "RSI momentum",
            self.threshold(
                n(data, "rsi_14"), 45, 55
            )
        )

        self.add_vote(
            votes,
            "Stochastic momentum",
            self.threshold(
                n(data, "stochastic_k"), 40, 60
            )
        )

        self.add_vote(
            votes,
            "Stochastic K versus D",
            self.compare(
                n(data, "stochastic_k"),
                n(data, "stochastic_d")
            )
        )

        self.add_vote(
            votes,
            "Money Flow Index",
            self.threshold(
                n(data, "mfi_14"), 45, 55
            )
        )

        return self.build_category(votes)

    # =====================================
    # VOLUME ANALYSIS
    # =====================================

    def calculate_volume_score(self, data):

        votes = []
        n = self.get_number

        self.add_vote(
            votes,
            "OBV versus OBV moving average",
            self.compare(
                n(data, "obv"),
                n(data, "obv_sma_20")
            )
        )

        self.add_vote(
            votes,
            "Price versus rolling VWAP",
            self.compare(
                n(data, "close"),
                n(data, "rolling_vwap_20")
            )
        )

        self.add_vote(
            votes,
            "Chaikin Money Flow",
            self.threshold(
                n(data, "cmf_20"),
                -0.05, 0.05
            )
        )

        return self.build_category(votes)

    # =====================================
    # MARKET STRUCTURE ANALYSIS
    # =====================================

    def calculate_structure_score(self, data):

        votes = []
        n = self.get_number

        close = n(data, "close")
        support = n(data, "support_20")
        resistance = n(data, "resistance_20")

        position = None

        if (
            close is not None
            and support is not None
            and resistance is not None
            and resistance > support
        ):

            position = (
                (close - support)
                / (resistance - support)
            )

        self.add_vote(
            votes,
            "Position within previous range",
            self.threshold(
                position, 0.40, 0.60
            )
        )

        self.add_vote(
            votes,
            "Price versus Donchian midpoint",
            self.compare(
                close,
                n(data, "donchian_middle")
            )
        )

        up = n(data, "breakout_up")
        down = n(data, "breakout_down")

        breakout_vote = None

        if up is not None and down is not None:

            if up == 1 and down == 0:
                breakout_vote = 1

            elif down == 1 and up == 0:
                breakout_vote = -1

            else:
                breakout_vote = 0

        self.add_vote(
            votes,
            "Price breakout",
            breakout_vote
        )

        return self.build_category(votes)

    # =====================================
    # OVERALL WEIGHTED SCORE
    # =====================================

    def calculate_overall_score(
        self, categories
    ):

        weighted_score = 0.0
        available_weight = 0.0
        weighted_coverage = 0.0

        for name, weight in self.WEIGHTS.items():

            category = categories[name]

            coverage = (
                category["coverage_percent"]
                / 100
            )

            weighted_coverage += weight * coverage

            if category["score"] is None:
                continue

            effective_weight = weight * coverage

            weighted_score += (
                category["score"]
                * effective_weight
            )

            available_weight += effective_weight

        coverage_percent = round(
            weighted_coverage * 100, 2
        )

        if (
            available_weight == 0
            or weighted_coverage < self.MIN_COVERAGE
        ):
            return None, coverage_percent

        score = (
            weighted_score / available_weight
        )

        return (
            round(max(-100, min(100, score)), 2),
            coverage_percent
        )

    # =====================================
    # SIGNAL CLASSIFICATION
    # =====================================

    @staticmethod
    def classify_signal(score):

        if score is None:
            return "insufficient_data"

        if score >= 60:
            return "strong_bullish"

        if score >= 20:
            return "bullish"

        if score <= -60:
            return "strong_bearish"

        if score <= -20:
            return "bearish"

        return "neutral"

    # =====================================
    # INDICATOR AGREEMENT
    # =====================================

    def calculate_agreement(self, categories):

        bullish = sum(
            c["bullish_votes"]
            for c in categories.values()
        )

        bearish = sum(
            c["bearish_votes"]
            for c in categories.values()
        )

        neutral = sum(
            c["neutral_votes"]
            for c in categories.values()
        )

        total = bullish + bearish + neutral

        agreement = None

        if total:
            agreement = round(
                max(bullish, bearish, neutral)
                / total * 100,
                2
            )

        return {
            "bullish_votes": bullish,
            "bearish_votes": bearish,
            "neutral_votes": neutral,
            "total_available_votes": total,
            "agreement_percent": agreement
        }

    # =====================================
    # RISK ASSESSMENT
    # =====================================

    def assess_risk(self, data):

        n = self.get_number

        atr = n(data, "normalized_atr")

        volatility = n(
            data, "historical_volatility_20"
        )

        rsi = n(data, "rsi_14")
        mfi = n(data, "mfi_14")
        rvol = n(data, "relative_volume")

        adx = n(data, "adx_14")

        warnings = []
        risk_scores = []

        if atr is not None:

            if atr >= 5:
                risk_scores.append(3)
                warnings.append(
                    "Very large daily price ranges"
                )

            elif atr >= 3:
                risk_scores.append(2)
                warnings.append(
                    "Elevated daily price ranges"
                )

            elif atr >= 1.5:
                risk_scores.append(1)

            else:
                risk_scores.append(0)

        if volatility is not None:

            if volatility >= 60:
                risk_scores.append(3)
                warnings.append(
                    "Very high historical volatility"
                )

            elif volatility >= 35:
                risk_scores.append(2)
                warnings.append(
                    "Elevated historical volatility"
                )

            elif volatility >= 20:
                risk_scores.append(1)

            else:
                risk_scores.append(0)

        if rsi is not None:

            if rsi > 70:
                warnings.append(
                    "RSI indicates overbought conditions"
                )

            elif rsi < 30:
                warnings.append(
                    "RSI indicates oversold conditions"
                )

        if mfi is not None:

            if mfi > 80:
                warnings.append(
                    "MFI indicates overbought conditions"
                )

            elif mfi < 20:
                warnings.append(
                    "MFI indicates oversold conditions"
                )

        if rvol is not None:

            if rvol < 0.8:
                warnings.append(
                    "Below-average trading volume"
                )

            elif rvol >= 2:
                warnings.append(
                    "Unusually high trading activity"
                )

        if adx is not None and adx < 20:

            warnings.append(
                "Weak trend or sideways market"
            )

        levels = {
            0: "low",
            1: "moderate",
            2: "high",
            3: "very_high"
        }

        risk_level = (
            levels[max(risk_scores)]
            if risk_scores
            else "insufficient_data"
        )

        return {
            "risk_level": risk_level,
            "normalized_atr": atr,
            "annualized_volatility": volatility,
            "risk_metrics_available": len(risk_scores),
            "warnings": warnings
        }

    # =====================================
    # EXPLAINABILITY ENGINE
    # =====================================

    def generate_explanations(
        self, categories
    ):

        bullish_factors = []
        bearish_factors = []
        neutral_factors = []
        missing_factors = []

        for category in categories.values():

            for item in category["indicators"]:

                name = item["indicator"]
                vote = item["vote"]

                if vote == 1:
                    bullish_factors.append(name)

                elif vote == -1:
                    bearish_factors.append(name)

                elif vote == 0:
                    neutral_factors.append(name)

                else:
                    missing_factors.append(name)

        return {
            "bullish_factors": bullish_factors,
            "bearish_factors": bearish_factors,
            "neutral_factors": neutral_factors,
            "missing_factors": missing_factors
        }

    # =====================================
    # SIGNAL GENERATION ENGINE
    # =====================================

    def analyze_indicators(self, data):

        categories = {
            "trend":
                self.calculate_trend_score(data),

            "momentum":
                self.calculate_momentum_score(data),

            "volume":
                self.calculate_volume_score(data),

            "market_structure":
                self.calculate_structure_score(data)
        }

        score, coverage = (
            self.calculate_overall_score(
                categories
            )
        )

        signal = self.classify_signal(score)

        agreement = self.calculate_agreement(
            categories
        )

        risk = self.assess_risk(data)

        explanations = self.generate_explanations(
            categories
        )

        if coverage < 100:

            risk["warnings"].append(
                "Some technical indicators are unavailable"
            )

        if score is None:

            risk["warnings"].append(
                "Insufficient indicator coverage"
            )

        return {
            "symbol": data.get("symbol"),
            "period": data.get("period"),
            "date": data.get("date"),
            "close": self.get_number(data, "close"),

            "overall_score": score,
            "signal": signal,
            "data_coverage_percent": coverage,

            "category_scores": categories,
            "indicator_agreement": agreement,
            "risk_assessment": risk,
            "explanation": explanations,

            "methodology": "weighted_rule_based_v1",

            "disclaimer": (
                "Technical market classification only. "
                "Not a validated price prediction "
                "or investment recommendation."
            )
        }

    # =====================================
    # PUBLIC SIGNAL SERVICE
    # =====================================

    def get_signal(self, symbol, period="1y"):

        technical_data = (
            advanced_service.get_technical_summary(
                symbol, period
            )
        )

        return self.analyze_indicators(
            technical_data
        )


signal_service = SignalAnalysisService()
