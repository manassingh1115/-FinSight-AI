
import math
from datetime import datetime, timezone

import yfinance as yf


class FundamentalAnalysisError(Exception):
    pass


class FundamentalAnalysisService:

    WEIGHTS = {
        "valuation": 0.25,
        "profitability": 0.30,
        "financial_health": 0.25,
        "growth": 0.20
    }

    MIN_COVERAGE = 0.60

    # =====================================
    # SAFE DATA CONVERSION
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

    def percentage(self, value):

        value = self.safe_number(value)

        if value is None:
            return None

        return round(value * 100, 4)

    def safe_divide(self, numerator, denominator):

        numerator = self.safe_number(numerator)
        denominator = self.safe_number(denominator)

        if (
            numerator is None
            or denominator is None
            or denominator == 0
        ):
            return None

        return round(numerator / denominator, 4)

    # =====================================
    # FETCH COMPANY INFORMATION
    # =====================================

    def fetch_company_data(self, symbol):

        symbol = symbol.strip().upper()

        if not symbol:
            raise FundamentalAnalysisError(
                "Stock symbol cannot be empty"
            )

        try:

            ticker = yf.Ticker(symbol)
            info = ticker.info

            if not isinstance(info, dict) or not info:
                raise FundamentalAnalysisError(
                    "Company information unavailable"
                )

            if not any(
                info.get(key) is not None
                for key in [
                    "longName",
                    "shortName",
                    "marketCap",
                    "regularMarketPrice"
                ]
            ):
                raise FundamentalAnalysisError(
                    "Invalid symbol or missing company data"
                )

            return info

        except FundamentalAnalysisError:
            raise

        except Exception as exc:

            raise FundamentalAnalysisError(
                "Unable to retrieve company information"
            ) from exc

    # =====================================
    # COMPANY PROFILE
    # =====================================

    def extract_profile(self, info, symbol):

        return {
            "symbol": symbol.strip().upper(),

            "company_name": (
                info.get("longName")
                or info.get("shortName")
                or symbol
            ),

            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "country": info.get("country"),
            "currency": info.get("currency"),

            "financial_currency":
                info.get("financialCurrency"),

            "quote_type": info.get("quoteType"),

            "market_cap": self.safe_number(
                info.get("marketCap")
            ),

            "enterprise_value": self.safe_number(
                info.get("enterpriseValue")
            ),

            "beta": self.safe_number(
                info.get("beta")
            ),

            "employees": self.safe_number(
                info.get("fullTimeEmployees")
            )
        }

    # =====================================
    # VALUATION METRICS
    # =====================================

    def extract_valuation(self, info):

        n = self.safe_number

        peg = info.get("trailingPegRatio")

        if peg is None:
            peg = info.get("pegRatio")

        return {
            "trailing_pe": n(
                info.get("trailingPE")
            ),

            "forward_pe": n(
                info.get("forwardPE")
            ),

            "price_to_book": n(
                info.get("priceToBook")
            ),

            "peg_ratio": n(peg),

            "price_to_sales": n(
                info.get(
                    "priceToSalesTrailing12Months"
                )
            ),

            "enterprise_to_ebitda": n(
                info.get("enterpriseToEbitda")
            ),

            "trailing_eps": n(
                info.get("trailingEps")
            ),

            "forward_eps": n(
                info.get("forwardEps")
            ),

            "book_value": n(
                info.get("bookValue")
            )
        }

    # =====================================
    # PROFITABILITY METRICS
    # =====================================

    def extract_profitability(self, info):

        p = self.percentage

        return {
            "roe_percent": p(
                info.get("returnOnEquity")
            ),

            "roa_percent": p(
                info.get("returnOnAssets")
            ),

            "gross_margin_percent": p(
                info.get("grossMargins")
            ),

            "operating_margin_percent": p(
                info.get("operatingMargins")
            ),

            "profit_margin_percent": p(
                info.get("profitMargins")
            ),

            "ebitda_margin_percent": p(
                info.get("ebitdaMargins")
            )
        }

    # =====================================
    # FINANCIAL HEALTH
    # =====================================

    def extract_financial_health(self, info):

        n = self.safe_number

        total_debt = n(info.get("totalDebt"))
        total_cash = n(info.get("totalCash"))

        debt_to_equity = n(
            info.get("debtToEquity")
        )

        # Yahoo Finance normally expresses
        # debt-to-equity as a percentage.
        if debt_to_equity is not None:
            debt_to_equity = round(
                debt_to_equity / 100, 4
            )

        net_debt = None

        if (
            total_debt is not None
            and total_cash is not None
        ):
            net_debt = total_debt - total_cash

        return {
            "total_debt": total_debt,
            "total_cash": total_cash,
            "net_debt": net_debt,

            "debt_to_equity": debt_to_equity,

            "current_ratio": n(
                info.get("currentRatio")
            ),

            "quick_ratio": n(
                info.get("quickRatio")
            )
        }

    # =====================================
    # GROWTH METRICS
    # =====================================

    def extract_growth(self, info):

        p = self.percentage

        return {
            "revenue_growth_percent": p(
                info.get("revenueGrowth")
            ),

            "earnings_growth_percent": p(
                info.get("earningsGrowth")
            ),

            "quarterly_earnings_growth_percent": p(
                info.get("earningsQuarterlyGrowth")
            )
        }

    # =====================================
    # CASH FLOW ANALYSIS
    # =====================================

    def extract_cash_flow(self, info):

        n = self.safe_number

        free_cash_flow = n(
            info.get("freeCashflow")
        )

        operating_cash_flow = n(
            info.get("operatingCashflow")
        )

        market_cap = n(
            info.get("marketCap")
        )

        total_revenue = n(
            info.get("totalRevenue")
        )

        fcf_yield = None

        # Avoid comparing different currencies.
        if (
            info.get("currency")
            and info.get("financialCurrency")
            and info["currency"]
                == info["financialCurrency"]
            and market_cap is not None
            and market_cap > 0
        ):

            ratio = self.safe_divide(
                free_cash_flow,
                market_cap
            )

            if ratio is not None:
                fcf_yield = round(
                    ratio * 100, 4
                )

        fcf_margin = self.safe_divide(
            free_cash_flow,
            total_revenue
        )

        if fcf_margin is not None:
            fcf_margin = round(
                fcf_margin * 100, 4
            )

        return {
            "total_revenue": total_revenue,

            "free_cash_flow": free_cash_flow,

            "operating_cash_flow":
                operating_cash_flow,

            "fcf_yield_percent": fcf_yield,

            "fcf_margin_percent": fcf_margin,

            "ebitda": n(info.get("ebitda"))
        }

    # =====================================
    # DIVIDEND ANALYSIS
    # =====================================

    def extract_dividends(self, info):

        n = self.safe_number

        dividend_rate = n(
            info.get("dividendRate")
        )

        current_price = n(
            info.get("currentPrice")
        )

        if current_price is None:
            current_price = n(
                info.get("regularMarketPrice")
            )

        dividend_yield = None

        if (
            dividend_rate is not None
            and current_price is not None
            and current_price > 0
        ):

            dividend_yield = round(
                dividend_rate / current_price * 100,
                4
            )

        return {
            "annual_dividend_rate": dividend_rate,

            "dividend_yield_percent":
                dividend_yield,

            "payout_ratio_percent":
                self.percentage(
                    info.get("payoutRatio")
                )
        }

    # =====================================
    # SCORING UTILITIES
    # =====================================

    @staticmethod
    def score_higher(value, weak, strong):

        if value is None:
            return None

        if value >= strong:
            return 100

        if value >= weak:
            return 50

        return 0

    @staticmethod
    def score_lower(value, strong, weak):

        if value is None:
            return None

        if value <= strong:
            return 100

        if value <= weak:
            return 50

        return 0

    def score_positive_ratio(
        self, value, strong, weak
    ):

        if value is None or value <= 0:
            return None

        return self.score_lower(
            value, strong, weak
        )

    # =====================================
    # CATEGORY SCORING
    # =====================================

    @staticmethod
    def build_category(metrics):

        available = [
            score
            for score in metrics.values()
            if score is not None
        ]

        total = len(metrics)
        count = len(available)

        return {
            "score": round(
                sum(available) / count, 2
            ) if count else None,

            "available_metrics": count,
            "total_metrics": total,

            "coverage_percent": round(
                count / total * 100, 2
            ) if total else 0,

            "metric_scores": metrics
        }

    # =====================================
    # VALUATION SCORING
    # =====================================

    def score_valuation(self, data):

        return self.build_category({

            "trailing_pe":
                self.score_positive_ratio(
                    data["trailing_pe"], 20, 35
                ),

            "forward_pe":
                self.score_positive_ratio(
                    data["forward_pe"], 20, 35
                ),

            "price_to_book":
                self.score_positive_ratio(
                    data["price_to_book"], 3, 6
                ),

            "peg_ratio":
                self.score_positive_ratio(
                    data["peg_ratio"], 1, 2
                ),

            "price_to_sales":
                self.score_positive_ratio(
                    data["price_to_sales"], 3, 6
                )
        })

    # =====================================
    # PROFITABILITY SCORING
    # =====================================

    def score_profitability(self, data):

        return self.build_category({

            "roe":
                self.score_higher(
                    data["roe_percent"], 8, 15
                ),

            "roa":
                self.score_higher(
                    data["roa_percent"], 3, 8
                ),

            "profit_margin":
                self.score_higher(
                    data["profit_margin_percent"],
                    5, 15
                ),

            "operating_margin":
                self.score_higher(
                    data["operating_margin_percent"],
                    8, 20
                )
        })

    # =====================================
    # FINANCIAL HEALTH SCORING
    # =====================================

    def score_financial_health(self, data):

        debt = data["debt_to_equity"]

        # Negative D/E may indicate negative
        # equity, so do not reward it.
        if debt is not None and debt < 0:
            debt_score = None

        else:
            debt_score = self.score_lower(
                debt, 0.5, 1.5
            )

        return self.build_category({

            "debt_to_equity": debt_score,

            "current_ratio":
                self.score_higher(
                    data["current_ratio"],
                    1, 1.5
                ),

            "quick_ratio":
                self.score_higher(
                    data["quick_ratio"],
                    0.7, 1
                )
        })

    # =====================================
    # GROWTH SCORING
    # =====================================

    def score_growth(self, data):

        return self.build_category({

            "revenue_growth":
                self.score_higher(
                    data["revenue_growth_percent"],
                    0, 10
                ),

            "earnings_growth":
                self.score_higher(
                    data["earnings_growth_percent"],
                    0, 15
                )
        })

    # =====================================
    # OVERALL FUNDAMENTAL SCORE
    # =====================================

    def calculate_overall_score(
        self, categories
    ):

        weighted_score = 0.0
        available_weight = 0.0

        for name, weight in self.WEIGHTS.items():

            category = categories[name]

            coverage = (
                category["coverage_percent"] / 100
            )

            effective_weight = weight * coverage

            if category["score"] is None:
                continue

            weighted_score += (
                category["score"] * effective_weight
            )

            available_weight += effective_weight

        coverage_percent = round(
            available_weight * 100, 2
        )

        if available_weight < self.MIN_COVERAGE:
            return None, coverage_percent

        return (
            round(
                weighted_score / available_weight,
                2
            ),
            coverage_percent
        )

    # =====================================
    # FUNDAMENTAL CLASSIFICATION
    # =====================================

    @staticmethod
    def classify_fundamentals(score):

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
    # EXPLAINABILITY ENGINE
    # =====================================

    def generate_explanations(self, categories):

        strengths = []
        weaknesses = []
        moderate_factors = []
        missing_metrics = []

        for category, result in categories.items():

            for metric, score in (
                result["metric_scores"].items()
            ):

                name = f"{category}: {metric}"

                if score is None:
                    missing_metrics.append(name)

                elif score == 100:
                    strengths.append(name)

                elif score == 0:
                    weaknesses.append(name)

                else:
                    moderate_factors.append(name)

        return {
            "strengths": strengths,
            "weaknesses": weaknesses,
            "moderate_factors": moderate_factors,
            "missing_metrics": missing_metrics
        }

    # =====================================
    # FINANCIAL RISK WARNINGS
    # =====================================

    def generate_warnings(
        self, valuation, profitability,
        health, growth, cash_flow
    ):

        warnings = []

        eps = valuation["trailing_eps"]
        debt = health["debt_to_equity"]
        current = health["current_ratio"]
        margin = profitability["profit_margin_percent"]
        revenue = growth["revenue_growth_percent"]
        earnings = growth["earnings_growth_percent"]
        fcf = cash_flow["free_cash_flow"]

        if eps is not None and eps <= 0:
            warnings.append(
                "Non-positive trailing earnings per share"
            )

        if debt is not None:

            if debt < 0:
                warnings.append(
                    "Negative debt-to-equity ratio; "
                    "possible negative shareholder equity"
                )

            elif debt > 2:
                warnings.append(
                    "Elevated financial leverage"
                )

        if current is not None and current < 1:
            warnings.append(
                "Potential short-term liquidity pressure"
            )

        if margin is not None and margin < 0:
            warnings.append(
                "Negative net profit margin"
            )

        if revenue is not None and revenue < 0:
            warnings.append(
                "Declining revenue"
            )

        if earnings is not None and earnings < 0:
            warnings.append(
                "Declining earnings"
            )

        if fcf is not None and fcf < 0:
            warnings.append(
                "Negative free cash flow"
            )

        return warnings

    # =====================================
    # COMPLETE FUNDAMENTAL ANALYSIS
    # =====================================

    def analyze_company(self, info, symbol):

        profile = self.extract_profile(
            info, symbol
        )

        valuation = self.extract_valuation(info)

        profitability = (
            self.extract_profitability(info)
        )

        health = self.extract_financial_health(info)

        growth = self.extract_growth(info)

        cash_flow = self.extract_cash_flow(info)

        dividends = self.extract_dividends(info)

        categories = {
            "valuation":
                self.score_valuation(valuation),

            "profitability":
                self.score_profitability(
                    profitability
                ),

            "financial_health":
                self.score_financial_health(
                    health
                ),

            "growth":
                self.score_growth(growth)
        }

        score, coverage = (
            self.calculate_overall_score(
                categories
            )
        )

        warnings = self.generate_warnings(
            valuation,
            profitability,
            health,
            growth,
            cash_flow
        )

        sector = str(
            profile.get("sector") or ""
        ).lower()

        quote_type = str(
            profile.get("quote_type") or ""
        ).upper()

        # Generic industrial-company ratios
        # are unsuitable for financial firms.
        if "financial" in sector:

            score = None

            warnings.append(
                "Sector-specific scoring is required "
                "for banks and financial companies"
            )

        if quote_type and quote_type != "EQUITY":

            score = None

            warnings.append(
                "Fundamental scoring currently "
                "supports individual equities only"
            )

        if coverage < 100:

            warnings.append(
                "Some financial metrics are unavailable"
            )

        if score is None:

            warnings.append(
                "A reliable generic score is unavailable"
            )

        return {
            "symbol": symbol.strip().upper(),

            "company_profile": profile,

            "valuation": valuation,

            "profitability": profitability,

            "financial_health": health,

            "growth": growth,

            "cash_flow": cash_flow,

            "dividends": dividends,

            "fundamental_score": score,

            "classification":
                self.classify_fundamentals(score),

            "data_coverage_percent": coverage,

            "category_scores": categories,

            "explanation":
                self.generate_explanations(
                    categories
                ),

            "warnings": warnings,

            "data_retrieved_at":
                datetime.now(timezone.utc).isoformat(),

            "data_source": "Yahoo Finance",

            "methodology":
                "generic_fundamental_scoring_v1",

            "disclaimer": (
                "Heuristic financial analysis. "
                "Not an intrinsic valuation model "
                "or investment recommendation."
            )
        }

    # =====================================
    # PUBLIC SERVICE
    # =====================================

    def get_fundamental_summary(self, symbol):

        info = self.fetch_company_data(symbol)

        return self.analyze_company(
            info, symbol
        )


fundamental_service = FundamentalAnalysisService()
