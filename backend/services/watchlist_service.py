from backend.security.ownership import owner_id

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models import (
    Stock,
    Watchlist,
    WatchlistItem
)

from backend.services.storage import storage_service

from backend.services.market_data import (
    market_service,
    MarketDataError
)


class WatchlistError(Exception):
    pass


class WatchlistNotFound(WatchlistError):
    pass


class WatchlistConflict(WatchlistError):
    pass


class WatchlistService:

    def _get_watchlist(
        self,
        db: Session,
        watchlist_id: int
    ):
        watchlist = db.query(Watchlist).filter(Watchlist.id == watchlist_id, Watchlist.owner_id == owner_id(db)).first()

        if watchlist is None:
            raise WatchlistNotFound(
                "Watchlist not found"
            )

        return watchlist

    def _serialize(self, watchlist):

        return {
            "id": watchlist.id,
            "name": watchlist.name,
            "description": watchlist.description,
            "total_stocks": len(watchlist.items),
            "created_at": watchlist.created_at,
            "updated_at": watchlist.updated_at,
            "stocks": [
                {
                    "symbol": item.stock.symbol,
                    "company_name":
                        item.stock.company_name,
                    "added_at": item.added_at
                }
                for item in watchlist.items
            ]
        }

    def create_watchlist(
        self,
        db: Session,
        name: str,
        description: str = None
    ):
        name = name.strip()

        if not name:
            raise WatchlistError(
                "Watchlist name cannot be empty"
            )

        watchlist = Watchlist(
            owner_id=owner_id(db),
            name=name,
            description=description
        )

        try:
            db.add(watchlist)
            db.commit()
            db.refresh(watchlist)

            return self._serialize(watchlist)

        except IntegrityError as exc:
            db.rollback()

            raise WatchlistConflict(
                "Watchlist name already exists"
            ) from exc

        except Exception:
            db.rollback()
            raise

    def get_all_watchlists(
        self,
        db: Session
    ):
        watchlists = db.scalars(
            select(Watchlist).where(Watchlist.owner_id == owner_id(db)).order_by(
                Watchlist.created_at.desc()
            )
        ).all()

        return {
            "total_watchlists": len(watchlists),
            "watchlists": [
                self._serialize(watchlist)
                for watchlist in watchlists
            ]
        }

    def get_watchlist(
        self,
        db: Session,
        watchlist_id: int
    ):
        watchlist = self._get_watchlist(
            db,
            watchlist_id
        )

        return self._serialize(watchlist)

    def update_watchlist(
        self,
        db: Session,
        watchlist_id: int,
        updates: dict
    ):
        watchlist = self._get_watchlist(
            db,
            watchlist_id
        )

        if "name" in updates:
            name = updates["name"]

            if not name or not name.strip():
                raise WatchlistError(
                    "Watchlist name cannot be empty"
                )

            watchlist.name = name.strip()

        if "description" in updates:
            watchlist.description = updates[
                "description"
            ]

        try:
            db.commit()
            db.refresh(watchlist)

            return self._serialize(watchlist)

        except IntegrityError as exc:
            db.rollback()

            raise WatchlistConflict(
                "Watchlist name already exists"
            ) from exc

        except Exception:
            db.rollback()
            raise

    def delete_watchlist(
        self,
        db: Session,
        watchlist_id: int
    ):
        watchlist = self._get_watchlist(
            db,
            watchlist_id
        )

        try:
            db.delete(watchlist)
            db.commit()

            return {
                "status": "success",
                "message": "Watchlist deleted",
                "watchlist_id": watchlist_id
            }

        except Exception:
            db.rollback()
            raise

    def add_stock(
        self,
        db: Session,
        watchlist_id: int,
        symbol: str
    ):
        self._get_watchlist(
            db,
            watchlist_id
        )

        symbol = symbol.upper().strip()

        if not symbol:
            raise WatchlistError(
                "Stock symbol cannot be empty"
            )

        stock = db.scalar(
            select(Stock).where(
                Stock.symbol == symbol
            )
        )

        # Validate new symbols with Yahoo Finance.
        if stock is None:
            market_service.get_quote(symbol)

        try:
            stock = storage_service.get_or_create_stock(
                db,
                symbol
            )

            item = WatchlistItem(
                watchlist_id=watchlist_id,
                stock_id=stock.id
            )

            db.add(item)
            db.commit()

            return {
                "status": "success",
                "message": "Stock added to watchlist",
                "watchlist_id": watchlist_id,
                "symbol": symbol
            }

        except IntegrityError as exc:
            db.rollback()

            raise WatchlistConflict(
                "Stock already exists in watchlist "
                "or watchlist is unavailable"
            ) from exc

        except Exception:
            db.rollback()
            raise

    def remove_stock(
        self,
        db: Session,
        watchlist_id: int,
        symbol: str
    ):
        self._get_watchlist(
            db,
            watchlist_id
        )

        symbol = symbol.upper().strip()

        item = db.scalar(
            select(WatchlistItem)
            .join(Stock)
            .where(
                WatchlistItem.watchlist_id
                == watchlist_id,
                Stock.symbol == symbol
            )
        )

        if item is None:
            raise WatchlistNotFound(
                "Stock not found in watchlist"
            )

        try:
            db.delete(item)
            db.commit()

            return {
                "status": "success",
                "message": "Stock removed from watchlist",
                "watchlist_id": watchlist_id,
                "symbol": symbol
            }

        except Exception:
            db.rollback()
            raise

    def get_performance(
        self,
        db: Session,
        watchlist_id: int
    ):
        watchlist = self._get_watchlist(
            db,
            watchlist_id
        )

        name = watchlist.name

        symbols = [
            item.stock.symbol
            for item in watchlist.items
        ]

        # Release the database transaction before
        # making external network requests.
        db.rollback()

        results = []

        gainers = 0
        losers = 0
        unchanged = 0
        unavailable = 0
        changes = []

        for symbol in symbols:

            try:
                quote = market_service.get_quote(
                    symbol
                )

                change = quote.get(
                    "change_percent"
                )

                if change is None:
                    unavailable += 1

                else:
                    changes.append(change)

                    if change > 0:
                        gainers += 1

                    elif change < 0:
                        losers += 1

                    else:
                        unchanged += 1

                results.append({
                    **quote,
                    "status": "available"
                })

            except MarketDataError:

                unavailable += 1

                results.append({
                    "symbol": symbol,
                    "status": "unavailable"
                })

        average_change = (
            round(sum(changes) / len(changes), 4)
            if changes else None
        )

        return {
            "watchlist_id": watchlist_id,
            "name": name,
            "total_stocks": len(symbols),
            "gainers": gainers,
            "losers": losers,
            "unchanged": unchanged,
            "unavailable": unavailable,
            "average_change_percent": average_change,
            "stocks": results
        }


watchlist_service = WatchlistService()
