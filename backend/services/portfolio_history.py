
from datetime import date
from math import isfinite

import pandas as pd

from backend.services.market_data import (
    market_service,
    MarketDataError
)


class PortfolioHistoryError(Exception):
    pass


class PortfolioHistoryService:

    PERIODS = {
        "1mo": 30,
        "3mo": 90,
        "6mo": 180,
        "1y": 365,
        "2y": 730
    }

    def get_price_series(self, symbol, period):

        response = market_service.get_history(
            symbol,
            period
        )

        records = response["data"]

        if not records:
            raise PortfolioHistoryError(
                f"No historical data for {symbol}"
            )

        frame = pd.DataFrame(records)

        frame["date"] = pd.to_datetime(
            frame["date"],
            errors="coerce",
            utc=True
        ).dt.tz_convert(None).dt.normalize()

        frame["close"] = pd.to_numeric(
            frame["close"],
            errors="coerce"
        )

        frame = frame.dropna(
            subset=["date", "close"]
        )

        frame = frame[
            frame["close"].map(isfinite)
            & (frame["close"] > 0)
        ]

        frame = (
            frame.sort_values("date")
            .drop_duplicates(
                subset="date",
                keep="last"
            )
        )

        if frame.empty:
            raise PortfolioHistoryError(
                f"No valid historical prices for {symbol}"
            )

        return frame.set_index("date")["close"]


    def normalize_holdings(self, holdings):

        normalized = []

        for holding in holdings:

            if isinstance(holding, dict):

                item = holding

            else:

                item = {
                    "symbol": holding.symbol,
                    "quantity": holding.quantity,
                    "purchase_price": holding.purchase_price,
                    "purchase_date": holding.purchase_date
                }

            symbol = str(
                item["symbol"]
            ).strip().upper()

            quantity = float(
                item["quantity"]
            )

            purchase_price = float(
                item["purchase_price"]
            )

            purchase_date = pd.Timestamp(
                item["purchase_date"]
            ).normalize()

            if (
                not symbol
                or not isfinite(quantity)
                or not isfinite(purchase_price)
                or quantity <= 0
                or purchase_price <= 0
                or pd.isna(purchase_date)
            ):

                raise PortfolioHistoryError(
                    f"Invalid holding: {symbol}"
                )

            if purchase_date.date() > date.today():

                raise PortfolioHistoryError(
                    f"Future purchase date: {symbol}"
                )

            normalized.append({
                "symbol": symbol,
                "quantity": quantity,
                "purchase_price": purchase_price,
                "purchase_date": purchase_date,
                "investment": quantity * purchase_price
            })

        return normalized


    def calculate(
        self,
        holdings,
        currency="INR",
        period="1y"
    ):

        if period not in self.PERIODS:

            raise PortfolioHistoryError(
                f"Unsupported period: {period}"
            )

        if currency not in ("INR", "USD"):

            raise PortfolioHistoryError(
                "Unsupported portfolio currency"
            )

        holdings = self.normalize_holdings(
            holdings
        )

        if not holdings:

            return {
                "status": "empty",
                "currency": currency,
                "period": period,
                "summary": None,
                "data": [],
                "unavailable": []
            }

        symbols = sorted({
            holding["symbol"]
            for holding in holdings
        })

        prices = {}

        unavailable = []

        for symbol in symbols:

            try:

                prices[symbol] = (
                    self.get_price_series(
                        symbol,
                        period
                    )
                )

            except (
                MarketDataError,
                PortfolioHistoryError
            ) as exc:

                unavailable.append({
                    "symbol": symbol,
                    "error": str(exc)
                })

        if not prices:

            return {
                "status": "unavailable",
                "currency": currency,
                "period": period,
                "summary": None,
                "data": [],
                "unavailable": unavailable
            }

        calendar = sorted(set().union(
            *[
                set(series.index)
                for series in prices.values()
            ]
        ))

        results = []

        for current_date in calendar:

            invested = 0.0

            valued_investment = 0.0

            valued_market_value = 0.0

            active_holdings = 0

            valued_holdings = 0

            for holding in holdings:

                if (
                    holding["purchase_date"]
                    > current_date
                ):

                    continue

                active_holdings += 1

                invested += holding["investment"]

                series = prices.get(
                    holding["symbol"]
                )

                if series is None:

                    continue

                available_prices = series.loc[
                    series.index <= current_date
                ]

                if available_prices.empty:

                    continue

                price_date = (
                    available_prices.index[-1]
                )

                if (
                    current_date - price_date
                ).days > 7:

                    continue

                if (
                    price_date
                    < holding["purchase_date"]
                ):

                    continue

                price = float(
                    available_prices.iloc[-1]
                )

                market_value = (
                    holding["quantity"] * price
                )

                valued_investment += (
                    holding["investment"]
                )

                valued_market_value += (
                    market_value
                )

                valued_holdings += 1

            if active_holdings == 0:

                continue

            complete = (
                active_holdings == valued_holdings
            )

            profit_loss = (
                valued_market_value - invested
                if complete
                else None
            )

            return_percent = (
                profit_loss / invested * 100
                if complete and invested > 0
                else None
            )

            results.append({

                "date": current_date.strftime(
                    "%Y-%m-%d"
                ),

                "invested_amount": round(
                    invested,
                    2
                ),

                "portfolio_value": (
                    round(valued_market_value, 2)
                    if complete
                    else None
                ),

                "profit_loss": (
                    round(profit_loss, 2)
                    if profit_loss is not None
                    else None
                ),

                "return_percent": (
                    round(return_percent, 4)
                    if return_percent is not None
                    else None
                ),

                "valued_investment": round(
                    valued_investment,
                    2
                ),

                "valued_market_value": round(
                    valued_market_value,
                    2
                ),

                "active_holdings": active_holdings,

                "valued_holdings": valued_holdings,

                "status": (
                    "complete"
                    if complete
                    else "partial"
                )

            })

        if not results:

            return {
                "status": "empty",
                "currency": currency,
                "period": period,
                "summary": None,
                "data": [],
                "unavailable": unavailable
            }

        complete_records = [
            row for row in results
            if row["status"] == "complete"
        ]

        latest = results[-1]

        values = [
            row["portfolio_value"]
            for row in complete_records
        ]

        return {

            "status": (
                "complete"
                if (
                    not unavailable
                    and len(complete_records)
                    == len(results)
                )
                else "partial"
            ),

            "currency": currency,

            "period": period,

            "summary": {

                "start_date": results[0]["date"],

                "end_date": latest["date"],

                "total_records": len(results),

                "complete_records": len(
                    complete_records
                ),

                "latest_investment": (
                    latest["invested_amount"]
                ),

                "latest_portfolio_value": (
                    latest["portfolio_value"]
                ),

                "latest_profit_loss": (
                    latest["profit_loss"]
                ),

                "latest_return_percent": (
                    latest["return_percent"]
                ),

                "highest_portfolio_value": (
                    max(values)
                    if values
                    else None
                ),

                "lowest_portfolio_value": (
                    min(values)
                    if values
                    else None
                )

            },

            "data": results,

            "unavailable": unavailable,

            "methodology": (
                "Historical reconstruction of "
                "currently recorded purchase lots"
            ),

            "limitations": [

                "Previously sold holdings are not included.",

                "Dividends, fees and taxes are not included.",

                "Corporate actions may affect comparability.",

                "Returns represent unrealized cost-basis returns.",

                "This is not a transaction-based investment return.",

                "Missing prices are carried forward for at most seven calendar days."

            ],

            "source": "Yahoo Finance"

        }


portfolio_history_service = PortfolioHistoryService()
