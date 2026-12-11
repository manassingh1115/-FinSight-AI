
import json

from datetime import date, timedelta

from backend.services.portfolio_history import (
    portfolio_history_service
)


def main():

    holdings = [

        {
            "symbol": "RELIANCE.NS",
            "quantity": 100,
            "purchase_price": 1200,
            "purchase_date": (
                date.today() - timedelta(days=180)
            )
        },

        {
            "symbol": "TCS.NS",
            "quantity": 25,
            "purchase_price": 3000,
            "purchase_date": (
                date.today() - timedelta(days=150)
            )
        },

        {
            "symbol": "INFY.NS",
            "quantity": 50,
            "purchase_price": 1400,
            "purchase_date": (
                date.today() - timedelta(days=120)
            )
        }

    ]

    result = portfolio_history_service.calculate(
        holdings=holdings,
        currency="INR",
        period="1y"
    )

    print("=" * 60)

    print("FINSIGHT AI - PORTFOLIO HISTORY CHECK")

    print("=" * 60)

    print("Status:", result["status"])

    print("\nSUMMARY")

    print(json.dumps(
        result["summary"],
        indent=2,
        default=str
    ))

    print("\nLATEST FIVE RECORDS")

    print(json.dumps(
        result["data"][-5:],
        indent=2,
        default=str
    ))

    print("\nUNAVAILABLE SYMBOLS")

    print(json.dumps(
        result["unavailable"],
        indent=2
    ))

    assert result["status"] == "complete", (
        "Historical valuation is incomplete"
    )

    assert len(result["data"]) > 0

    latest = result["data"][-1]

    assert latest["invested_amount"] == 265000

    assert latest["portfolio_value"] is not None

    assert latest["valued_holdings"] == 3

    expected_profit = (
        latest["portfolio_value"]
        - latest["invested_amount"]
    )

    assert abs(
        latest["profit_loss"] - expected_profit
    ) < 0.02

    assert abs(
        latest["return_percent"]
        - expected_profit / 265000 * 100
    ) < 0.001

    print("\n" + "=" * 60)

    print("ALL PORTFOLIO HISTORY CHECKS PASSED")

    print("=" * 60)


if __name__ == "__main__":

    main()
