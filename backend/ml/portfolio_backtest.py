
import json
import numpy as np
import pandas as pd

from pathlib import Path


class PortfolioBacktestService:

    INITIAL_CAPITAL = 100000.0
    TRANSACTION_COST = 0.001
    SLIPPAGE = 0.0005
    PROBABILITY_THRESHOLD = 0.60
    MAX_POSITIONS = 5
    MAX_ALLOCATION = 0.20

    OUTPUT_DIR = Path("ml_models")

    # =====================================
    # LOAD HISTORICAL PREDICTIONS
    # =====================================

    def load_predictions(self, horizon):

        path = (
            self.OUTPUT_DIR
            / f"walk_forward_predictions_{horizon}d.csv"
        )

        if not path.exists():
            raise FileNotFoundError(
                f"Run walk-forward validation first: {path}"
            )

        df = pd.read_csv(path)

        required = [
            "symbol",
            "date",
            f"target_date_{horizon}d",
            "upward_probability"
        ]

        missing = [
            c for c in required
            if c not in df.columns
        ]

        if missing:
            raise ValueError(
                f"Missing prediction columns: {missing}"
            )

        df["date"] = pd.to_datetime(df["date"])

        df["exit_date"] = pd.to_datetime(
            df[f"target_date_{horizon}d"]
        )

        df["upward_probability"] = pd.to_numeric(
            df["upward_probability"],
            errors="raise"
        )

        if df[required].isna().any().any():
            raise ValueError("Missing prediction data")

        if not df["upward_probability"].between(0, 1).all():
            raise ValueError("Invalid probabilities")

        if df.duplicated(["symbol", "date"]).any():
            raise ValueError("Duplicate predictions")

        if not (df["exit_date"] > df["date"]).all():
            raise ValueError("Invalid target dates")

        return df.sort_values("date")

    # =====================================
    # LOAD HISTORICAL MARKET PRICES
    # =====================================

    def load_prices(self):

        path = Path(
            "data/processed/engineered_features.csv"
        )

        df = pd.read_csv(path)

        required = [
            "symbol", "date", "open", "close"
        ]

        missing = [
            c for c in required
            if c not in df.columns
        ]

        if missing:
            raise ValueError(
                f"Missing price columns: {missing}"
            )

        df = df[required].copy()

        df["date"] = pd.to_datetime(df["date"])

        for column in ["open", "close"]:

            df[column] = pd.to_numeric(
                df[column],
                errors="raise"
            )

        if df.isna().any().any():
            raise ValueError("Missing price data")

        if not np.isfinite(
            df[["open", "close"]].to_numpy()
        ).all():
            raise ValueError("Invalid market prices")

        if (df[["open", "close"]] <= 0).any().any():
            raise ValueError("Non-positive market prices")

        if df.duplicated(["symbol", "date"]).any():
            raise ValueError("Duplicate market prices")

        return df.sort_values(
            ["symbol", "date"]
        ).reset_index(drop=True)

    # =====================================
    # PREPARE TRADING OPPORTUNITIES
    # =====================================

    def prepare_opportunities(
        self,
        predictions,
        prices
    ):

        # Restrict this INR simulation to NSE stocks.
        # Do not mix INR and USD prices.

        predictions = predictions[
            predictions["symbol"]
            .str.endswith(".NS")
        ].copy()

        if predictions.empty:
            raise ValueError(
                "No NSE stocks available for INR backtest"
            )

        opportunities = []

        for symbol, group in predictions.groupby(
            "symbol"
        ):

            stock = prices[
                prices["symbol"] == symbol
            ].sort_values("date")

            if stock.empty:
                continue

            dates = stock["date"].to_numpy(
                dtype="datetime64[ns]"
            )

            for row in group.itertuples():

                if (
                    row.upward_probability
                    < self.PROBABILITY_THRESHOLD
                ):
                    continue

                # Signal is known after the close.
                # Enter strictly on a later session.

                entry_index = np.searchsorted(
                    dates,
                    np.datetime64(row.date),
                    side="right"
                )

                exit_index = np.searchsorted(
                    dates,
                    np.datetime64(row.exit_date)
                )

                if (
                    entry_index >= len(stock)
                    or exit_index >= len(stock)
                    or entry_index > exit_index
                ):
                    continue

                entry = stock.iloc[entry_index]
                exit_row = stock.iloc[exit_index]

                if exit_row["date"] != row.exit_date:
                    continue

                opportunities.append({

                    "symbol": symbol,

                    "signal_date": row.date,

                    "entry_date": entry["date"],

                    "exit_date": exit_row["date"],

                    "entry_open": float(
                        entry["open"]
                    ),

                    "exit_close": float(
                        exit_row["close"]
                    ),

                    "probability": float(
                        row.upward_probability
                    )
                })

        columns = [
            "symbol",
            "signal_date",
            "entry_date",
            "exit_date",
            "entry_open",
            "exit_close",
            "probability"
        ]

        return pd.DataFrame(
            opportunities,
            columns=columns
        ).sort_values(
            ["entry_date", "probability", "symbol"],
            ascending=[True, False, True]
        )

    # =====================================
    # CALCULATE PERFORMANCE METRICS
    # =====================================

    def calculate_metrics(self, equity, trades):

        values = equity["equity"].astype(float)

        returns = values.pct_change().dropna()

        running_max = values.cummax()

        drawdown = values / running_max - 1

        total_return = (
            values.iloc[-1]
            / self.INITIAL_CAPITAL - 1
        )

        volatility = (
            float(returns.std(ddof=1))
            if len(returns) > 1
            else 0.0
        )

        sharpe = (
            float(
                np.sqrt(252)
                * returns.mean()
                / volatility
            )
            if volatility > 0
            else None
        )

        wins = (
            int((trades["net_profit"] > 0).sum())
            if not trades.empty
            else 0
        )

        return {

            "initial_capital": self.INITIAL_CAPITAL,

            "final_capital": round(
                float(values.iloc[-1]), 2
            ),

            "net_profit": round(
                float(values.iloc[-1])
                - self.INITIAL_CAPITAL,
                2
            ),

            "total_return_percent": round(
                float(total_return * 100), 4
            ),

            "maximum_drawdown_percent": round(
                float(-drawdown.min() * 100), 4
            ),

            "annualized_volatility_percent": round(
                volatility * np.sqrt(252) * 100,
                4
            ),

            "sharpe_ratio": (
                round(sharpe, 4)
                if sharpe is not None
                else None
            ),

            "total_trades": len(trades),

            "winning_trades": wins,

            "win_rate_percent": (
                round(wins / len(trades) * 100, 4)
                if len(trades)
                else None
            ),

            "total_transaction_costs": (
                round(float(trades["fees"].sum()), 2)
                if len(trades)
                else 0.0
            ),

            "total_slippage_costs": (
                round(float(trades["slippage_cost"].sum()), 2)
                if len(trades)
                else 0.0
            )
        }

    # =====================================
    # PORTFOLIO SIMULATION
    # =====================================

    def simulate(
        self,
        opportunities,
        prices,
        start_date,
        end_date
    ):

        cash = self.INITIAL_CAPITAL

        positions = {}

        trades = []

        equity_history = []

        last_prices = {}

        prices = prices[
            prices["symbol"].str.endswith(".NS")
        ].copy()

        calendar = sorted(
            prices.loc[
                prices["date"].between(
                    start_date,
                    end_date
                ),
                "date"
            ].unique()
        )

        if not calendar:
            raise ValueError("Empty trading calendar")

        price_lookup = prices.set_index(
            ["date", "symbol"]
        )["close"].to_dict()

        grouped = {
            date: group
            for date, group in opportunities.groupby(
                "entry_date"
            )
        }

        equity_history.append({

            "date": pd.Timestamp(start_date)
            - pd.Timedelta(days=1),

            "cash": cash,

            "invested_value": 0.0,

            "equity": cash,

            "open_positions": 0
        })

        for date in calendar:

            date = pd.Timestamp(date)

            # ---------------------------------
            # ENTER POSITIONS AT MARKET OPEN
            # ---------------------------------

            candidates = grouped.get(date)

            if candidates is not None:

                previous_equity = (
                    equity_history[-1]["equity"]
                )

                for row in candidates.itertuples():

                    if len(positions) >= self.MAX_POSITIONS:
                        break

                    if row.symbol in positions:
                        continue

                    budget = min(
                        cash,
                        previous_equity
                        * self.MAX_ALLOCATION
                    )

                    entry_price = (
                        row.entry_open
                        * (1 + self.SLIPPAGE)
                    )

                    quantity = int(
                        budget
                        / (
                            entry_price
                            * (1 + self.TRANSACTION_COST)
                        )
                    )

                    if quantity <= 0:
                        continue

                    gross = quantity * entry_price

                    fee = (
                        gross * self.TRANSACTION_COST
                    )

                    total_cost = gross + fee

                    if total_cost > cash:
                        continue

                    cash -= total_cost

                    positions[row.symbol] = {

                        "symbol": row.symbol,

                        "signal_date": row.signal_date,

                        "entry_date": date,

                        "exit_date": row.exit_date,

                        "quantity": quantity,

                        "entry_price": entry_price,

                        "entry_fee": fee,

                        "entry_slippage": (
                            quantity
                            * (entry_price - row.entry_open)
                        ),

                        "total_cost": total_cost,

                        "probability": row.probability
                    }

                    last_prices[row.symbol] = (
                        row.entry_open
                    )

            # ---------------------------------
            # EXIT POSITIONS AT MARKET CLOSE
            # ---------------------------------

            for symbol in list(positions):

                position = positions[symbol]

                if date != position["exit_date"]:
                    continue

                close = price_lookup.get(
                    (date, symbol)
                )

                if close is None:
                    raise ValueError(
                        f"Missing exit price: {symbol}"
                    )

                exit_price = close * (
                    1 - self.SLIPPAGE
                )

                gross = (
                    position["quantity"]
                    * exit_price
                )

                fee = (
                    gross * self.TRANSACTION_COST
                )

                proceeds = gross - fee

                cash += proceeds

                profit = (
                    proceeds - position["total_cost"]
                )

                trades.append({

                    "symbol": symbol,

                    "signal_date": position["signal_date"],

                    "entry_date": position["entry_date"],

                    "exit_date": date,

                    "quantity": position["quantity"],

                    "entry_price": position["entry_price"],

                    "exit_price": exit_price,

                    "probability": position["probability"],

                    "net_profit": profit,

                    "return_percent": (
                        profit
                        / position["total_cost"] * 100
                    ),

                    "fees": (
                        position["entry_fee"] + fee
                    ),

                    "slippage_cost": (
                        position["entry_slippage"]
                        + position["quantity"]
                        * (close - exit_price)
                    )
                })

                del positions[symbol]

            # ---------------------------------
            # DAILY MARK-TO-MARKET VALUATION
            # ---------------------------------

            invested_value = 0.0

            for symbol, position in positions.items():

                close = price_lookup.get(
                    (date, symbol)
                )

                if close is not None:
                    last_prices[symbol] = close

                invested_value += (
                    position["quantity"]
                    * last_prices[symbol]
                )

            equity_history.append({

                "date": date,

                "cash": cash,

                "invested_value": invested_value,

                "equity": cash + invested_value,

                "open_positions": len(positions)
            })

            if cash < -0.000001:
                raise ValueError("Negative cash balance")

        if positions:
            raise ValueError(
                "Unclosed positions at simulation end"
            )

        equity = pd.DataFrame(equity_history)

        trade_history = pd.DataFrame(
            trades,
            columns=[
                "symbol",
                "signal_date",
                "entry_date",
                "exit_date",
                "quantity",
                "entry_price",
                "exit_price",
                "probability",
                "net_profit",
                "return_percent",
                "fees",
                "slippage_cost"
            ]
        )

        return equity, trade_history

    # =====================================
    # COMPLETE BACKTEST
    # =====================================

    def run(self, horizon=5):

        if horizon not in (1, 5, 10):
            raise ValueError("Invalid prediction horizon")

        predictions = self.load_predictions(
            horizon
        )

        prices = self.load_prices()

        nse = predictions[
            predictions["symbol"].str.endswith(".NS")
        ]

        if nse.empty:
            raise ValueError("No NSE predictions")

        opportunities = self.prepare_opportunities(
            predictions,
            prices
        )

        equity, trades = self.simulate(

            opportunities,

            prices,

            nse["date"].min(),

            nse["exit_date"].max()
        )

        metrics = self.calculate_metrics(
            equity,
            trades
        )

        self.OUTPUT_DIR.mkdir(
            parents=True,
            exist_ok=True
        )

        equity.to_csv(
            self.OUTPUT_DIR
            / f"portfolio_equity_{horizon}d.csv",
            index=False
        )

        trades.to_csv(
            self.OUTPUT_DIR
            / f"portfolio_trades_{horizon}d.csv",
            index=False
        )

        report = {

            "status": "completed",

            "horizon": horizon,

            "currency": "INR",

            "strategy": "long_only",

            "configuration": {

                "initial_capital": self.INITIAL_CAPITAL,

                "transaction_cost": self.TRANSACTION_COST,

                "slippage": self.SLIPPAGE,

                "probability_threshold": (
                    self.PROBABILITY_THRESHOLD
                ),

                "max_positions": self.MAX_POSITIONS,

                "max_allocation": self.MAX_ALLOCATION
            },

            "opportunities": len(opportunities),

            "metrics": metrics
        }

        path = (
            self.OUTPUT_DIR
            / f"portfolio_backtest_{horizon}d.json"
        )

        path.write_text(
            json.dumps(
                report,
                indent=4,
                allow_nan=False
            ),
            encoding="utf-8"
        )

        print("\nFINSIGHT AI - PORTFOLIO BACKTEST")

        print(json.dumps(report, indent=4))

        print("\nPORTFOLIO BACKTEST COMPLETED")

        return report


portfolio_backtest_service = PortfolioBacktestService()


if __name__ == "__main__":

    portfolio_backtest_service.run(5)
