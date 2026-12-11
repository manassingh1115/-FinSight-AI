
import math
import logging

from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor

from backend.services.signal_analysis import (
    signal_service
)

from backend.services.fundamental_engine import (
    fundamental_service
)


logger = logging.getLogger(__name__)


class FinancialIntelligenceService:

    TECHNICAL_WEIGHT = 0.45
    FUNDAMENTAL_WEIGHT = 0.55

    # =====================================
    # SAFE NUMBER CONVERSION
    # =====================================

    @staticmethod
    def safe_number(value):

        if value is None:
            return None

        try:
            value = float(value)

            if math.isfinite(value):
                return value

        except (TypeError, ValueError):
            pass

        return None

    # =====================================
    # TECHNICAL SCORE NORMALIZATION
    # =====================================

    def normalize_technical_score(self, score):

        score = self.safe_number(score)

        if score is None:
            return None

        if not -100 <= score <= 100:
            return None

        return round(
            (score + 100) / 2,
            4
        )

    # =====================================
    # COMBINED SCORE CALCULATION
    # =====================================

    def calculate_combined_score(
        self, technical_score,
        fundamental_score
    ):

        technical = (
            self.normalize_technical_score(
                technical_score
            )
        )

        fundamental = self.safe_number(
            fundamental_score
        )

        if (
            fundamental is not None
            and not 0 <= fundamental <= 100
        ):
            fundamental = None

        # Both engines must be available
        # for a genuine combined assessment.

        if technical is None or fundamental is None:
            return None

        combined = (
            technical * self.TECHNICAL_WEIGHT
            + fundamental * self.FUNDAMENTAL_WEIGHT
        )

        return round(combined, 2)

    # =====================================
    # COMBINED CLASSIFICATION
    # =====================================

    @staticmethod
    def classify_score(score):

        if score is None:
            return "insufficient_data"

        if score >= 80:
            return "very_strong"

        if score >= 65:
            return "strong"

        if score >= 45:
            return "moderate"

        if score >= 30:
            return "weak"

        return "very_weak"

    # =====================================
    # CONFLICT DETECTION
    # =====================================

    def detect_conflict(
        self, technical_score,
        fundamental_score
    ):

        technical = (
            self.normalize_technical_score(
                technical_score
            )
        )

        fundamental = self.safe_number(
            fundamental_score
        )

        if (
            technical is None
            or fundamental is None
            or not 0 <= fundamental <= 100
        ):

            return {
                "status": "insufficient_data",
                "conflict_detected": None,
                "score_difference": None,
                "explanation": (
                    "Both scores are required "
                    "for comparison."
                )
            }

        difference = abs(
            technical - fundamental
        )

        if technical >= 60 and fundamental < 45:

            status = (
                "bullish_technical_weak_fundamental"
            )

            explanation = (
                "Positive market conditions coexist "
                "with weak fundamental scores."
            )

            conflict = True

        elif technical <= 40 and fundamental >= 65:

            status = (
                "bearish_technical_strong_fundamental"
            )

            explanation = (
                "Negative market conditions coexist "
                "with strong fundamental scores."
            )

            conflict = True

        elif difference >= 30:

            status = "significant_score_difference"

            explanation = (
                "Technical and fundamental "
                "assessments differ substantially."
            )

            conflict = True

        elif technical >= 60 and fundamental >= 65:

            status = "positive_alignment"

            explanation = (
                "Technical and fundamental "
                "assessments are both positive."
            )

            conflict = False

        elif technical <= 40 and fundamental < 45:

            status = "negative_alignment"

            explanation = (
                "Technical and fundamental "
                "assessments are both weak."
            )

            conflict = False

        else:

            status = "mixed_conditions"

            explanation = (
                "The assessments show mixed "
                "or moderate conditions."
            )

            conflict = False

        return {
            "status": status,
            "conflict_detected": conflict,
            "score_difference": round(
                difference, 2
            ),
            "explanation": explanation
        }

    # =====================================
    # COMBINED RISK ASSESSMENT
    # =====================================

    def assess_combined_risk(
        self, technical, fundamental,
        conflict
    ):

        technical = technical or {}
        fundamental = fundamental or {}

        technical_risk = technical.get(
            "risk_assessment", {}
        )

        market_risk = technical_risk.get(
            "risk_level",
            "insufficient_data"
        )

        market_warnings = technical_risk.get(
            "warnings", []
        )

        fundamental_warnings = fundamental.get(
            "warnings", []
        )

        health = fundamental.get(
            "financial_health", {}
        )

        profitability = fundamental.get(
            "profitability", {}
        )

        cash_flow = fundamental.get(
            "cash_flow", {}
        )

        debt = self.safe_number(
            health.get("debt_to_equity")
        )

        current_ratio = self.safe_number(
            health.get("current_ratio")
        )

        margin = self.safe_number(
            profitability.get(
                "profit_margin_percent"
            )
        )

        fcf = self.safe_number(
            cash_flow.get("free_cash_flow")
        )

        risk_values = []

        # Financial leverage risk

        if debt is not None:

            if debt < 0 or debt > 3:
                risk_values.append(3)

            elif debt > 2:
                risk_values.append(2)

            elif debt > 1:
                risk_values.append(1)

            else:
                risk_values.append(0)

        # Liquidity risk

        if current_ratio is not None:

            if current_ratio < 0.5:
                risk_values.append(3)

            elif current_ratio < 1:
                risk_values.append(2)

            elif current_ratio < 1.5:
                risk_values.append(1)

            else:
                risk_values.append(0)

        # Profitability risk

        if margin is not None:

            if margin < 0:
                risk_values.append(2)

            elif margin < 5:
                risk_values.append(1)

            else:
                risk_values.append(0)

        # Cash flow risk

        if fcf is not None:

            risk_values.append(
                2 if fcf < 0 else 0
            )

        levels = {
            0: "low",
            1: "moderate",
            2: "high",
            3: "very_high"
        }

        risk_mapping = {
            value: key
            for key, value in levels.items()
        }

        profile = fundamental.get(
            "company_profile", {}
        )

        sector = str(
            profile.get("sector") or ""
        ).lower()

        quote_type = str(
            profile.get("quote_type") or ""
        ).upper()

        unsupported = (
            "financial" in sector
            or (
                quote_type
                and quote_type != "EQUITY"
            )
        )

        if unsupported:
            risk_values = []

        business_risk = (
            levels[max(risk_values)]
            if risk_values
            else "insufficient_data"
        )

        available_risks = [
            risk_mapping[risk]
            for risk in [
                market_risk,
                business_risk
            ]
            if risk in risk_mapping
        ]

        overall_risk = (
            levels[max(available_risks)]
            if available_risks
            else "insufficient_data"
        )

        warnings = list(
            dict.fromkeys(
                market_warnings
                + fundamental_warnings
            )
        )

        if conflict.get("conflict_detected"):

            warnings.append(
                "Technical and fundamental "
                "assessments disagree."
            )

        if unsupported:

            warnings.append(
                "Generic business risk scoring "
                "is unsuitable for this asset."
            )

        if len(available_risks) < 2:

            warnings.append(
                "Combined risk assessment "
                "has incomplete coverage."
            )

        return {
            "overall_risk": overall_risk,
            "market_risk": market_risk,
            "business_risk": business_risk,

            "business_metrics_available":
                len(risk_values),

            "risk_sources_available":
                len(available_risks),

            "warnings": warnings
        }

    # =====================================
    # DATA COVERAGE
    # =====================================

    def calculate_coverage(
        self, technical, fundamental
    ):

        technical = technical or {}
        fundamental = fundamental or {}

        technical_coverage = self.safe_number(
            technical.get(
                "data_coverage_percent"
            )
        )

        fundamental_coverage = self.safe_number(
            fundamental.get(
                "data_coverage_percent"
            )
        )

        technical_coverage = max(
            0, min(100, technical_coverage or 0)
        )

        fundamental_coverage = max(
            0, min(100, fundamental_coverage or 0)
        )

        combined_coverage = (
            technical_coverage
            * self.TECHNICAL_WEIGHT
            + fundamental_coverage
            * self.FUNDAMENTAL_WEIGHT
        )

        return {
            "technical_coverage_percent":
                technical_coverage,

            "fundamental_coverage_percent":
                fundamental_coverage,

            "combined_coverage_percent":
                round(combined_coverage, 2)
        }

    # =====================================
    # EXPLAINABILITY ENGINE
    # =====================================

    def generate_explanation(
        self, technical, fundamental,
        combined_score, conflict
    ):

        technical = technical or {}
        fundamental = fundamental or {}

        technical_explanation = technical.get(
            "explanation", {}
        )

        fundamental_explanation = fundamental.get(
            "explanation", {}
        )

        classification = self.classify_score(
            combined_score
        )

        if combined_score is None:

            summary = (
                "A complete financial assessment "
                "cannot be generated because one "
                "or both scores are unavailable."
            )

        else:

            summary = (
                f"The combined financial score "
                f"is {combined_score:.2f}/100, "
                f"classified as "
                f"{classification.replace('_', ' ')}. "
                f"{conflict['explanation']}"
            )

        return {
            "summary": summary,

            "technical_positive_factors":
                technical_explanation.get(
                    "bullish_factors", []
                ),

            "technical_negative_factors":
                technical_explanation.get(
                    "bearish_factors", []
                ),

            "fundamental_strengths":
                fundamental_explanation.get(
                    "strengths", []
                ),

            "fundamental_weaknesses":
                fundamental_explanation.get(
                    "weaknesses", []
                ),

            "missing_technical_factors":
                technical_explanation.get(
                    "missing_factors", []
                ),

            "missing_fundamental_metrics":
                fundamental_explanation.get(
                    "missing_metrics", []
                )
        }

    # =====================================
    # REPORT GENERATION
    # =====================================

    def build_report(
        self, symbol, period,
        technical=None,
        fundamental=None,
        errors=None
    ):

        technical_data = technical or {}
        fundamental_data = fundamental or {}

        technical_score = self.safe_number(
            technical_data.get(
                "overall_score"
            )
        )

        fundamental_score = self.safe_number(
            fundamental_data.get(
                "fundamental_score"
            )
        )

        combined_score = (
            self.calculate_combined_score(
                technical_score,
                fundamental_score
            )
        )

        conflict = self.detect_conflict(
            technical_score,
            fundamental_score
        )

        risk = self.assess_combined_risk(
            technical,
            fundamental,
            conflict
        )

        coverage = self.calculate_coverage(
            technical,
            fundamental
        )

        explanation = self.generate_explanation(
            technical,
            fundamental,
            combined_score,
            conflict
        )

        if technical is None and fundamental is None:
            status = "failed"

        elif combined_score is None:
            status = "partial"

        else:
            status = "complete"

        return {
            "symbol": symbol.strip().upper(),
            "period": period,
            "status": status,

            "company_profile":
                fundamental_data.get(
                    "company_profile", {}
                ),

            "latest_close":
                technical_data.get("close"),

            "market_data_date":
                technical_data.get("date"),

            "fundamental_data_retrieved_at":
                fundamental_data.get(
                    "data_retrieved_at"
                ),

            "scores": {
                "technical_score":
                    technical_score,

                "normalized_technical_score":
                    self.normalize_technical_score(
                        technical_score
                    ),

                "fundamental_score":
                    fundamental_score,

                "combined_score":
                    combined_score
            },

            "classification": {
                "technical_signal":
                    technical_data.get(
                        "signal",
                        "insufficient_data"
                    ),

                "fundamental_classification":
                    fundamental_data.get(
                        "classification",
                        "insufficient_data"
                    ),

                "overall_classification":
                    self.classify_score(
                        combined_score
                    )
            },

            "weights": {
                "technical":
                    self.TECHNICAL_WEIGHT,

                "fundamental":
                    self.FUNDAMENTAL_WEIGHT
            },

            "data_coverage": coverage,

            "conflict_analysis": conflict,

            "risk_assessment": risk,

            "explanation": explanation,

            "technical_analysis": technical,

            "fundamental_analysis": fundamental,

            "errors": errors or {},

            "generated_at":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "methodology":
                "combined_intelligence_v1",

            "disclaimer": (
                "Heuristic financial analysis only. "
                "Scores are not calibrated probabilities, "
                "validated forecasts or investment "
                "recommendations."
            )
        }

    # =====================================
    # PARALLEL SERVICE EXECUTION
    # =====================================

    def get_intelligence_report(
        self, symbol, period="1y"
    ):

        symbol = symbol.strip().upper()

        if not symbol:
            raise ValueError(
                "Stock symbol cannot be empty"
            )

        technical = None
        fundamental = None
        errors = {}

        with ThreadPoolExecutor(
            max_workers=2
        ) as executor:

            technical_future = executor.submit(
                signal_service.get_signal,
                symbol,
                period
            )

            fundamental_future = executor.submit(
                fundamental_service.get_fundamental_summary,
                symbol
            )

            try:

                technical = (
                    technical_future.result()
                )

            except Exception:

                logger.exception(
                    "Technical analysis failed for %s",
                    symbol
                )

                errors["technical"] = (
                    "Technical analysis unavailable"
                )

            try:

                fundamental = (
                    fundamental_future.result()
                )

            except Exception:

                logger.exception(
                    "Fundamental analysis failed for %s",
                    symbol
                )

                errors["fundamental"] = (
                    "Fundamental analysis unavailable"
                )

        return self.build_report(
            symbol=symbol,
            period=period,
            technical=technical,
            fundamental=fundamental,
            errors=errors
        )


intelligence_service = FinancialIntelligenceService()
