
import json

from datetime import date
from uuid import uuid4

from backend.database.connection import SessionLocal

from backend.services.portfolio_service import (
    portfolio_service
)


def run_portfolio_check():

    db = SessionLocal()

    portfolio_id = None

    try:

        print("=" * 60)
        print("FINSIGHT AI - PORTFOLIO TEST")
        print("=" * 60)

        portfolio = portfolio_service.create_portfolio(

            db,

            name=f"Portfolio Test {uuid4().hex[:8]}",

            description="Temporary integration test",

            currency="INR"

        )

        portfolio_id = portfolio["id"]

        print("\n[OK] Portfolio created")

        print(
            json.dumps(
                portfolio,
                indent=2,
                default=str
            )
        )

        test_holdings = [

            {
                "symbol": "RELIANCE.NS",
                "quantity": 100,
                "purchase_price": 1200
            },

            {
                "symbol": "TCS.NS",
                "quantity": 25,
                "purchase_price": 3000
            },

            {
                "symbol": "INFY.NS",
                "quantity": 50,
                "purchase_price": 1400
            }

        ]

        holding_ids = []

        for stock in test_holdings:

            holding = portfolio_service.add_holding(

                db,

                portfolio_id,

                stock["symbol"],

                stock["quantity"],

                stock["purchase_price"],

                date.today()

            )

            holding_ids.append(holding["id"])

            print(
                f"[OK] Added {stock['symbol']}"
            )

        details = portfolio_service.get_portfolio(
            db,
            portfolio_id
        )

        assert len(details["holdings"]) == 3

        print("\n[OK] Holdings retrieved")

        analytics = portfolio_service.get_analytics(
            db,
            portfolio_id
        )

        summary = analytics["summary"]

        assert summary["total_invested"] == 265000

        assert summary["total_holdings"] == 3

        assert analytics["status"] == "complete", (
            analytics["unavailable"]
        )

        assert summary["current_value"] is not None

        print("\n[OK] Portfolio valuation calculated")

        print("\nPORTFOLIO SUMMARY")

        print(
            json.dumps(
                summary,
                indent=2,
                default=str
            )
        )

        print("\nSTOCK ALLOCATION")

        print(
            json.dumps(
                analytics["stock_allocation"],
                indent=2,
                default=str
            )
        )

        print("\nSECTOR ALLOCATION")

        print(
            json.dumps(
                analytics["sector_allocation"],
                indent=2,
                default=str
            )
        )

        allocation_total = sum(

            item["allocation_percent"]

            for item in analytics[
                "stock_allocation"
            ]

        )

        assert abs(allocation_total - 100) < 0.001

        print("\n[OK] Allocation totals 100%")

        updated = portfolio_service.update_holding(

            db,

            portfolio_id,

            holding_ids[0],

            {"quantity": 110}

        )

        assert updated["quantity"] == 110

        print("[OK] Holding updated")

        portfolio_service.update_portfolio(

            db,

            portfolio_id,

            {
                "description":
                    "Updated integration test"
            }

        )

        print("[OK] Portfolio updated")

        portfolio_service.remove_holding(

            db,

            portfolio_id,

            holding_ids[-1]

        )

        details = portfolio_service.get_portfolio(
            db,
            portfolio_id
        )

        assert len(details["holdings"]) == 2

        print("[OK] Holding removed")

        print("\n" + "=" * 60)

        print("ALL PORTFOLIO CHECKS PASSED")

        print("=" * 60)

    finally:

        db.rollback()

        try:

            if portfolio_id is not None:

                portfolio_service.delete_portfolio(
                    db,
                    portfolio_id
                )

                print(
                    "[OK] Temporary test portfolio deleted"
                )

        finally:

            db.close()


if __name__ == "__main__":

    run_portfolio_check()
