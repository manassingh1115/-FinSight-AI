
import math
import time
from functools import lru_cache

import yfinance as yf


MARKET_INDICES = {
    "NIFTY 50": "^NSEI",
    "SENSEX": "^BSESN",
    "BANK NIFTY": "^NSEBANK",
    "S&P 500": "^GSPC",
    "NASDAQ": "^IXIC",
    "DOW JONES": "^DJI",
    "FTSE 100": "^FTSE",
    "NIKKEI 225": "^N225"
}


class MarketDataError(Exception):
    pass


def safe_number(value):
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None


class MarketDataService:

    @staticmethod
    @lru_cache(maxsize=256)
    def _download_history(symbol, period, cache_bucket):
        try:
            ticker = yf.Ticker(symbol)

            data = ticker.history(
                period=period,
                interval="1d",
                auto_adjust=False,
                timeout=15,
                raise_errors=True
            )

            if data.empty:
                raise MarketDataError(
                    f"No market data available for {symbol}"
                )

            return data

        except MarketDataError:
            raise

        except Exception as exc:
            raise MarketDataError(
                f"Unable to retrieve market data for {symbol}"
            ) from exc

    def get_history(self, symbol, period="1y"):
        symbol = symbol.upper().strip()

        cache_bucket = int(time.time() // 300)

        data = self._download_history(
            symbol,
            period,
            cache_bucket
        )

        records = []

        for date, row in data.iterrows():
            volume = safe_number(row.get("Volume"))

            records.append({
                "date": date.strftime("%Y-%m-%d"),
                "open": safe_number(row.get("Open")),
                "high": safe_number(row.get("High")),
                "low": safe_number(row.get("Low")),
                "close": safe_number(row.get("Close")),
                "adjusted_close": safe_number(
                    row.get("Adj Close")
                ),
                "volume": int(volume)
                if volume is not None else None
            })

        return {
            "symbol": symbol,
            "period": period,
            "total_records": len(records),
            "source": "Yahoo Finance",
            "data": records
        }

    def get_quote(self, symbol):
        symbol = symbol.upper().strip()

        history = self.get_history(symbol, "5d")

        records = [
            row for row in history["data"]
            if row["close"] is not None
        ]

        if not records:
            raise MarketDataError(
                f"No valid closing price for {symbol}"
            )

        latest = records[-1]
        price = latest["close"]

        previous_close = (
            records[-2]["close"]
            if len(records) > 1 else None
        )

        change = None
        change_percent = None

        if previous_close is not None:
            change = price - previous_close

            if previous_close != 0:
                change_percent = (
                    change / previous_close
                ) * 100

        return {
            "symbol": symbol,
            "price": price,
            "previous_close": previous_close,
            "change": round(change, 4)
            if change is not None else None,
            "change_percent": round(change_percent, 4)
            if change_percent is not None else None,
            "open": latest["open"],
            "high": latest["high"],
            "low": latest["low"],
            "volume": latest["volume"],
            "date": latest["date"],
            "price_type": "Latest available daily bar",
            "source": "Yahoo Finance"
        }

    @staticmethod
    @lru_cache(maxsize=128)
    def _download_company_info(symbol, cache_bucket):
        try:
            info = yf.Ticker(symbol).info

            if not info or not (
                info.get("longName")
                or info.get("shortName")
            ):
                raise MarketDataError(
                    f"No company information for {symbol}"
                )

            return info

        except MarketDataError:
            raise

        except Exception as exc:
            raise MarketDataError(
                f"Unable to retrieve company information for {symbol}"
            ) from exc

    def get_company_info(self, symbol):
        symbol = symbol.upper().strip()

        cache_bucket = int(time.time() // 900)

        info = self._download_company_info(
            symbol,
            cache_bucket
        )

        return {
            "symbol": symbol,
            "company_name": info.get(
                "longName", info.get("shortName")
            ),
            "sector": info.get("sector"),
            "industry": info.get("industry"),
            "country": info.get("country"),
            "exchange": info.get("exchange"),
            "currency": info.get("currency"),
            "website": info.get("website"),
            "market_cap": safe_number(
                info.get("marketCap")
            ),
            "pe_ratio": safe_number(
                info.get("trailingPE")
            ),
            "forward_pe": safe_number(
                info.get("forwardPE")
            ),
            "eps": safe_number(
                info.get("trailingEps")
            ),
            "revenue": safe_number(
                info.get("totalRevenue")
            ),
            "profit_margin": safe_number(
                info.get("profitMargins")
            ),
            "52_week_high": safe_number(
                info.get("fiftyTwoWeekHigh")
            ),
            "52_week_low": safe_number(
                info.get("fiftyTwoWeekLow")
            ),
            "beta": safe_number(info.get("beta")),
            "description": info.get(
                "longBusinessSummary"
            ),
            "source": "Yahoo Finance"
        }

    def get_market_overview(self):
        results = []

        for name, symbol in MARKET_INDICES.items():
            try:
                quote = self.get_quote(symbol)

                results.append({
                    "name": name,
                    **quote,
                    "status": "available"
                })

            except MarketDataError:
                results.append({
                    "name": name,
                    "symbol": symbol,
                    "status": "unavailable"
                })

        return {
            "total_indices": len(results),
            "indices": results
        }

    def search_stocks(self, query):
        try:
            search = yf.Search(
                query,
                max_results=10,
                news_count=0,
                timeout=10
            )

            results = []

            for item in search.quotes:
                results.append({
                    "symbol": item.get("symbol"),
                    "name": item.get(
                        "longname",
                        item.get("shortname")
                    ),
                    "exchange": item.get("exchange"),
                    "type": item.get("quoteType")
                })

            return {
                "query": query,
                "total_results": len(results),
                "results": results
            }

        except Exception as exc:
            raise MarketDataError(
                "Stock search is temporarily unavailable"
            ) from exc


market_service = MarketDataService()
