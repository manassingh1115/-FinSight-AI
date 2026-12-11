
import json
import numpy as np
import pandas as pd

from pathlib import Path
from datetime import datetime, timezone


class RiskAnalysisService:

    MODEL_DIR = Path("ml_models")

    PRICE_PATH = Path(
        "data/processed/engineered_features.csv"
    )

    TRADING_DAYS = 252
    RISK_FREE_RATE = 0.0
    TRANSACTION_COST = 0.001
    SLIPPAGE = 0.0005

    # =====================================
    # LOAD BACKTEST DATA
    # =====================================

    def load_backtest(self, horizon):

        equity_path = (
            self.MODEL_DIR
            / f"portfolio_equity_{horizon}d.csv"
        )

        trades_path = (
            self.MODEL_DIR
            / f"portfolio_trades_{horizon}d.csv"
        )

        report_path = (
            self.MODEL_DIR
            / f"portfolio_backtest_{horizon}d.json"
        )

        for path in [
            equity_path,
            trades_path,
            report_path
        ]:

            if not path.exists():

                raise FileNotFoundError(
                    f"Missing backtest file: {path}"
                )

        equity = pd.read_csv(equity_path)
        trades = pd.read_csv(trades_path)

        report = json.loads(
            report_path.read_text(
                encoding="utf-8"
            )
        )

        equity["date"] = pd.to_datetime(
            equity["date"]
        )

        equity = equity.sort_values(
            "date"
        ).reset_index(drop=True)

        if len(equity) < 2:
            raise ValueError("Insufficient equity data")

        if equity["date"].duplicated().any():
            raise ValueError("Duplicate equity dates")

        if not np.isfinite(equity["equity"]).all():
            raise ValueError("Invalid equity values")

        if (equity["equity"] <= 0).any():
            raise ValueError("Non-positive equity")

        return equity, trades, report

    # =====================================
    # LOAD BENCHMARK PRICES
    # =====================================

    def load_prices(self):

        df = pd.read_csv(self.PRICE_PATH)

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

        df["date"] = pd.to_datetime(
            df["date"]
        )

        df = df[
            df["symbol"].str.endswith(
                ".NS", na=False
            )
        ]

        for column in ["open", "close"]:

            df[column] = pd.to_numeric(
                df[column],
                errors="raise"
            )

        if df.empty:
            raise ValueError("No NSE price data")

        if df.isna().any().any():
            raise ValueError("Missing benchmark data")

        if not np.isfinite(
            df[["open", "close"]]
        ).all().all():

            raise ValueError("Invalid benchmark prices")

        if (df[["open", "close"]] <= 0).any().any():

            raise ValueError("Non-positive prices")

        if df.duplicated(
            ["symbol", "date"]
        ).any():

            raise ValueError("Duplicate price records")

        return df.sort_values(
            ["date", "symbol"]
        )

    # =====================================
    # BUY AND HOLD BENCHMARK
    # =====================================

    def build_benchmark(
        self,
        equity,
        prices,
        initial_capital,
        transaction_cost,
        slippage
    ):

        dates = equity["date"].tolist()

        start_date = dates[1]
        end_date = dates[-1]

        # Select stocks available on the first
        # simulation trading session.

        initial_prices = prices[
            prices["date"] == start_date
        ]

        if initial_prices.empty:

            raise ValueError(
                "No benchmark prices on start date"
            )

        symbols = sorted(
            initial_prices["symbol"].unique()
        )

        allocation = (
            initial_capital / len(symbols)
        )

        cash = initial_capital
        holdings = {}
        last_prices = {}

        for row in initial_prices.itertuples():

            entry_price = (
                row.open * (1 + slippage)
            )

            quantity = int(
                allocation
                / (
                    entry_price
                    * (1 + transaction_cost)
                )
            )

            if quantity <= 0:
                continue

            gross = quantity * entry_price

            fee = gross * transaction_cost

            cash -= gross + fee

            holdings[row.symbol] = quantity

            last_prices[row.symbol] = row.open

        lookup = prices.set_index(
            ["date", "symbol"]
        )["close"].to_dict()

        history = [{
            "date": dates[0],
            "benchmark_equity": initial_capital
        }]

        for date in dates[1:]:

            invested = 0.0

            for symbol, quantity in holdings.items():

                close = lookup.get(
                    (date, symbol)
                )

                if close is not None:

                    last_prices[symbol] = close

                current_price = last_prices[symbol]

                # Include liquidation costs
                # at the end of the simulation.

                if date == end_date:

                    if close is None:

                        raise ValueError(
                            f"Missing final benchmark "
                            f"price: {symbol}"
                        )

                    exit_price = (
                        current_price * (1 - slippage)
                    )

                    gross = quantity * exit_price

                    invested += gross * (
                        1 - transaction_cost
                    )

                else:

                    invested += (
                        quantity * current_price
                    )

            history.append({

                "date": date,

                "benchmark_equity": (
                    cash + invested
                )
            })

        return pd.DataFrame(history), symbols

    # =====================================
    # BASIC PERFORMANCE METRICS
    # =====================================

    def calculate_performance(
        self,
        values,
        dates
    ):

        values = pd.Series(
            values,
            dtype=float
        ).reset_index(drop=True)

        dates = pd.to_datetime(dates)

        returns = values.pct_change().dropna()

        total_return = (
            values.iloc[-1] / values.iloc[0] - 1
        )

        duration_days = (
            dates.max() - dates.min()
        ).days

        years = duration_days / 365.25

        cagr = (

            (
                values.iloc[-1]
                / values.iloc[0]
            ) ** (1 / years) - 1

            if years > 0
            else None
        )

        daily_risk_free = (
            (1 + self.RISK_FREE_RATE)
            ** (1 / self.TRADING_DAYS) - 1
        )

        excess_returns = (
            returns - daily_risk_free
        )

        volatility = (

            returns.std(ddof=1)

            if len(returns) > 1
            else 0.0
        )

        annualized_volatility = (
            volatility
            * np.sqrt(self.TRADING_DAYS)
        )

        sharpe = (

            excess_returns.mean()
            / volatility
            * np.sqrt(self.TRADING_DAYS)

            if volatility > 0
            else None
        )

        downside_deviation = np.sqrt(

            np.mean(
                np.minimum(
                    excess_returns, 0
                ) ** 2
            )
        )

        sortino = (

            excess_returns.mean()
            / downside_deviation
            * np.sqrt(self.TRADING_DAYS)

            if downside_deviation > 0
            else None
        )

        running_max = values.cummax()

        drawdown = (
            values / running_max - 1
        )

        maximum_drawdown = abs(
            drawdown.min()
        )

        calmar = (

            cagr / maximum_drawdown

            if cagr is not None
            and maximum_drawdown > 0

            else None
        )

        return {

            "initial_capital": float(
                values.iloc[0]
            ),

            "final_capital": float(
                values.iloc[-1]
            ),

            "total_return_percent": (
                total_return * 100
            ),

            "cagr_percent": (
                cagr * 100
                if cagr is not None
                else None
            ),

            "annualized_volatility_percent": (
                annualized_volatility * 100
            ),

            "maximum_drawdown_percent": (
                maximum_drawdown * 100
            ),

            "sharpe_ratio": sharpe,

            "sortino_ratio": sortino,

            "calmar_ratio": calmar,

            "duration_days": duration_days
        }

    # =====================================
    # RELATIVE PERFORMANCE
    # =====================================

    def calculate_relative_metrics(
        self,
        combined
    ):

        strategy = combined[
            "equity"
        ].pct_change().dropna()

        benchmark = combined[
            "benchmark_equity"
        ].pct_change().dropna()

        active_returns = (
            strategy - benchmark
        )

        benchmark_variance = (
            benchmark.var(ddof=1)
        )

        beta = (

            strategy.cov(benchmark)
            / benchmark_variance

            if benchmark_variance > 0
            else None
        )

        daily_rf = (
            (1 + self.RISK_FREE_RATE)
            ** (1 / self.TRADING_DAYS) - 1
        )

        alpha = (

            (
                strategy.mean()
                - daily_rf
                - beta * (
                    benchmark.mean() - daily_rf
                )
            ) * self.TRADING_DAYS

            if beta is not None
            else None
        )

        tracking_error = (

            active_returns.std(ddof=1)
            * np.sqrt(self.TRADING_DAYS)
        )

        information_ratio = (

            active_returns.mean()
            * self.TRADING_DAYS
            / tracking_error

            if tracking_error > 0
            else None
        )

        strategy_return = (

            combined["equity"].iloc[-1]
            / combined["equity"].iloc[0] - 1
        )

        benchmark_return = (

            combined["benchmark_equity"].iloc[-1]
            / combined["benchmark_equity"].iloc[0] - 1
        )

        return {

            "beta": beta,

            "annualized_alpha_percent": (

                alpha * 100

                if alpha is not None
                else None
            ),

            "tracking_error_percent": (
                tracking_error * 100
            ),

            "information_ratio": (
                information_ratio
            ),

            "correlation": (
                strategy.corr(benchmark)
            ),

            "excess_return_percentage_points": (

                strategy_return
                - benchmark_return

            ) * 100,

            "outperformed_benchmark": bool(

                strategy_return
                > benchmark_return
            )
        }

    # =====================================
    # TRADE PERFORMANCE
    # =====================================

    def analyze_trades(self, trades):

        if trades.empty:

            return {

                "total_trades": 0,
                "winning_trades": 0,
                "losing_trades": 0,
                "breakeven_trades": 0,
                "gross_profit": 0.0,
                "gross_loss": 0.0,
                "profit_factor": None,
                "win_rate_percent": None,
                "trade_expectancy": None
            }

        profits = pd.to_numeric(
            trades["net_profit"],
            errors="raise"
        )

        if not np.isfinite(profits).all():

            raise ValueError(
                "Invalid trade profits"
            )

        wins = profits[profits > 0]

        losses = profits[profits < 0]

        gross_profit = float(wins.sum())

        gross_loss = abs(
            float(losses.sum())
        )

        return {

            "total_trades": len(profits),

            "winning_trades": len(wins),

            "losing_trades": len(losses),

            "breakeven_trades": int(
                (profits == 0).sum()
            ),

            "gross_profit": gross_profit,

            "gross_loss": gross_loss,

            "profit_factor": (

                gross_profit / gross_loss

                if gross_loss > 0
                else None
            ),

            "win_rate_percent": (

                len(wins) / len(profits) * 100
            ),

            "average_winning_trade": (

                float(wins.mean())

                if len(wins)
                else None
            ),

            "average_losing_trade": (

                float(losses.mean())

                if len(losses)
                else None
            ),

            "best_trade": float(
                profits.max()
            ),

            "worst_trade": float(
                profits.min()
            ),

            "trade_expectancy": float(
                profits.mean()
            ),

            "net_profit": float(
                profits.sum()
            )
        }

    # =====================================
    # MONTHLY PERFORMANCE
    # =====================================

    def calculate_monthly_returns(
        self,
        combined
    ):

        df = combined.copy()

        df["month"] = (
            df["date"].dt.to_period("M")
        )

        monthly = []

        previous_strategy = float(
            df["equity"].iloc[0]
        )

        previous_benchmark = float(
            df["benchmark_equity"].iloc[0]
        )

        for month, group in df.groupby(
            "month",
            sort=True
        ):

            strategy_end = float(
                group["equity"].iloc[-1]
            )

            benchmark_end = float(
                group["benchmark_equity"].iloc[-1]
            )

            strategy_return = (

                strategy_end
                / previous_strategy - 1

            ) * 100

            benchmark_return = (

                benchmark_end
                / previous_benchmark - 1

            ) * 100

            monthly.append({

                "month": str(month),

                "strategy_return_percent": (
                    strategy_return
                ),

                "benchmark_return_percent": (
                    benchmark_return
                ),

                "excess_return_percentage_points": (

                    strategy_return
                    - benchmark_return
                )
            })

            previous_strategy = strategy_end

            previous_benchmark = benchmark_end

        return monthly

    # =====================================
    # JSON SERIALIZATION
    # =====================================

    @classmethod
    def json_safe(cls, value):

        if isinstance(value, dict):

            return {

                str(k): cls.json_safe(v)

                for k, v in value.items()
            }

        if isinstance(value, (list, tuple)):

            return [
                cls.json_safe(v)
                for v in value
            ]

        if isinstance(value, np.generic):

            return cls.json_safe(
                value.item()
            )

        if isinstance(value, float):

            return (

                round(value, 6)

                if np.isfinite(value)
                else None
            )

        return value

    # =====================================
    # COMPLETE RISK ANALYSIS
    # =====================================

    def run(self, horizon=5):

        if horizon not in (1, 5, 10):

            raise ValueError(
                "Invalid prediction horizon"
            )

        equity, trades, backtest = (
            self.load_backtest(horizon)
        )

        prices = self.load_prices()

        config = backtest["configuration"]

        initial_capital = float(
            config["initial_capital"]
        )

        transaction_cost = float(
            config["transaction_cost"]
        )

        slippage = float(
            config["slippage"]
        )

        benchmark, symbols = (
            self.build_benchmark(

                equity,

                prices,

                initial_capital,

                transaction_cost,

                slippage
            )
        )

        combined = equity.merge(

            benchmark,

            on="date",

            how="inner",

            validate="one_to_one"
        )

        if len(combined) != len(equity):

            raise ValueError(
                "Benchmark alignment failed"
            )

        strategy_metrics = (
            self.calculate_performance(

                combined["equity"],

                combined["date"]
            )
        )

        benchmark_metrics = (
            self.calculate_performance(

                combined["benchmark_equity"],

                combined["date"]
            )
        )

        relative_metrics = (
            self.calculate_relative_metrics(
                combined
            )
        )

        trade_metrics = (
            self.analyze_trades(trades)
        )

        monthly = (
            self.calculate_monthly_returns(
                combined
            )
        )

        combined["strategy_drawdown_percent"] = (

            combined["equity"]

            / combined["equity"].cummax()

            - 1

        ) * 100

        combined["benchmark_drawdown_percent"] = (

            combined["benchmark_equity"]

            / combined["benchmark_equity"].cummax()

            - 1

        ) * 100

        report = {

            "status": "completed",

            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),

            "horizon": horizon,

            "currency": "INR",

            "benchmark": {

                "type": "equal_weight_buy_and_hold",

                "symbols": symbols,

                "stock_count": len(symbols)
            },

            "strategy_performance": (
                strategy_metrics
            ),

            "benchmark_performance": (
                benchmark_metrics
            ),

            "relative_performance": (
                relative_metrics
            ),

            "trade_analysis": trade_metrics,

            "monthly_returns": monthly,

            "assumptions": {

                "annual_trading_days": (
                    self.TRADING_DAYS
                ),

                "risk_free_rate": (
                    self.RISK_FREE_RATE
                ),

                "transaction_cost": (
                    transaction_cost
                ),

                "slippage": slippage
            }
        }

        report = self.json_safe(report)

        combined.to_csv(

            self.MODEL_DIR
            / f"benchmark_equity_{horizon}d.csv",

            index=False
        )

        pd.DataFrame(monthly).to_csv(

            self.MODEL_DIR
            / f"monthly_performance_{horizon}d.csv",

            index=False
        )

        report_path = (

            self.MODEL_DIR
            / f"risk_analysis_{horizon}d.json"
        )

        report_path.write_text(

            json.dumps(
                report,
                indent=4,
                allow_nan=False
            ),

            encoding="utf-8"
        )

        print("\n" + "=" * 65)

        print("FINSIGHT AI - ADVANCED RISK ANALYSIS")

        print("=" * 65)

        print(json.dumps(report, indent=4))

        print("\nSTRATEGY VS BENCHMARK")

        print(

            "Strategy return:",

            report["strategy_performance"]
            ["total_return_percent"],

            "%"
        )

        print(

            "Benchmark return:",

            report["benchmark_performance"]
            ["total_return_percent"],

            "%"
        )

        print(

            "Outperformed benchmark:",

            report["relative_performance"]
            ["outperformed_benchmark"]
        )

        print("\nReport saved:", report_path)

        print("\nRISK ANALYSIS COMPLETED")

        return report


risk_analysis_service = RiskAnalysisService()


if __name__ == "__main__":

    risk_analysis_service.run(5)
