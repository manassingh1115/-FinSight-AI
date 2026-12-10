
from datetime import date

from sqlalchemy import select, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend.models import Stock, HistoricalPrice
from backend.services.market_data import market_service


class StorageService:

    def get_or_create_stock(
        self,
        db: Session,
        symbol: str
    ):
        symbol = symbol.upper().strip()

        statement = insert(Stock).values(
            symbol=symbol
        )

        statement = statement.on_conflict_do_nothing(
            index_elements=["symbol"]
        )

        db.execute(statement)

        stock = db.scalar(
            select(Stock).where(
                Stock.symbol == symbol
            )
        )

        return stock

    def sync_company(
        self,
        db: Session,
        symbol: str
    ):
        symbol = symbol.upper().strip()

        info = market_service.get_company_info(symbol)

        try:
            stock = self.get_or_create_stock(
                db,
                symbol
            )

            fields = [
                "company_name",
                "exchange",
                "sector",
                "industry",
                "currency",
                "country",
                "website",
                "pe_ratio",
                "eps"
            ]

            for field in fields:
                setattr(stock, field, info.get(field))

            market_cap = info.get("market_cap")

            stock.market_cap = (
                int(market_cap)
                if market_cap is not None
                else None
            )

            db.commit()
            db.refresh(stock)

            return {
                "status": "success",
                "symbol": stock.symbol,
                "company_name": stock.company_name,
                "stock_id": stock.id
            }

        except Exception:
            db.rollback()
            raise

    def sync_history(
        self,
        db: Session,
        symbol: str,
        period: str = "1y"
    ):
        symbol = symbol.upper().strip()

        history = market_service.get_history(
            symbol,
            period
        )

        try:
            stock = self.get_or_create_stock(
                db,
                symbol
            )

            stock_id = stock.id

            records = []

            for row in history["data"]:

                if row["close"] is None:
                    continue

                records.append({
                    "stock_id": stock_id,
                    "date": date.fromisoformat(
                        row["date"]
                    ),
                    "open": row["open"],
                    "high": row["high"],
                    "low": row["low"],
                    "close": row["close"],
                    "adjusted_close": row.get(
                        "adjusted_close"
                    ),
                    "volume": row["volume"]
                })

            # Insert records in batches.
            batch_size = 500

            for start in range(
                0,
                len(records),
                batch_size
            ):
                batch = records[
                    start:start + batch_size
                ]

                statement = insert(
                    HistoricalPrice
                ).values(batch)

                statement = (
                    statement.on_conflict_do_update(
                        constraint="uq_stock_date",
                        set_={
                            "open": statement.excluded.open,
                            "high": statement.excluded.high,
                            "low": statement.excluded.low,
                            "close": statement.excluded.close,
                            "adjusted_close":
                                statement.excluded.adjusted_close,
                            "volume":
                                statement.excluded.volume
                        }
                    )
                )

                db.execute(statement)

            total_stored = db.scalar(
                select(func.count(HistoricalPrice.id))
                .where(
                    HistoricalPrice.stock_id == stock_id
                )
            )

            db.commit()

            return {
                "status": "success",
                "symbol": symbol,
                "period": period,
                "records_processed": len(records),
                "total_stored_records": total_stored,
                "source": "Yahoo Finance",
                "storage": "PostgreSQL"
            }

        except Exception:
            db.rollback()
            raise

    def get_stored_history(
        self,
        db: Session,
        symbol: str,
        limit: int = 365
    ):
        symbol = symbol.upper().strip()

        stock = db.scalar(
            select(Stock).where(
                Stock.symbol == symbol
            )
        )

        if stock is None:
            return None

        prices = db.scalars(
            select(HistoricalPrice)
            .where(
                HistoricalPrice.stock_id == stock.id
            )
            .order_by(
                HistoricalPrice.date.desc()
            )
            .limit(limit)
        ).all()

        records = []

        for price in reversed(prices):
            records.append({
                "date": price.date.isoformat(),
                "open": price.open,
                "high": price.high,
                "low": price.low,
                "close": price.close,
                "adjusted_close": price.adjusted_close,
                "volume": price.volume
            })

        return {
            "symbol": symbol,
            "total_records": len(records),
            "source": "PostgreSQL",
            "data": records
        }

    def get_stored_stocks(self, db: Session):

        stocks = db.scalars(
            select(Stock).order_by(Stock.symbol)
        ).all()

        return {
            "total_stocks": len(stocks),
            "stocks": [
                {
                    "id": stock.id,
                    "symbol": stock.symbol,
                    "company_name": stock.company_name,
                    "sector": stock.sector,
                    "exchange": stock.exchange,
                    "currency": stock.currency,
                    "market_cap": stock.market_cap,
                    "pe_ratio": stock.pe_ratio,
                    "eps": stock.eps
                }
                for stock in stocks
            ]
        }

    def get_database_stats(self, db: Session):

        total_stocks = db.scalar(
            select(func.count(Stock.id))
        )

        total_prices = db.scalar(
            select(func.count(HistoricalPrice.id))
        )

        earliest_date = db.scalar(
            select(func.min(HistoricalPrice.date))
        )

        latest_date = db.scalar(
            select(func.max(HistoricalPrice.date))
        )

        return {
            "database": "PostgreSQL",
            "total_stocks": total_stocks,
            "total_historical_records": total_prices,
            "earliest_date": earliest_date,
            "latest_date": latest_date
        }


storage_service = StorageService()
