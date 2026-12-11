from backend.security.ownership import owner_id

from datetime import date
from decimal import Decimal, InvalidOperation
import re

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.database.portfolio_models import (
    Portfolio,
    PortfolioHolding
)

from backend.services.market_data import (
    market_service,
    MarketDataError
)


class PortfolioError(Exception):
    pass


class PortfolioNotFound(PortfolioError):
    pass


class PortfolioConflict(PortfolioError):
    pass


class PortfolioService:

    SUPPORTED_CURRENCIES = {"INR", "USD"}

    @staticmethod
    def to_decimal(value):

        try:
            result = Decimal(str(value))

            if not result.is_finite():
                raise PortfolioError(
                    "Value must be finite"
                )

            return result

        except (InvalidOperation, ValueError, TypeError) as exc:

            raise PortfolioError(
                "Invalid numeric value"
            ) from exc

    @staticmethod
    def serialize_portfolio(portfolio):

        return {
            "id": portfolio.id,
            "name": portfolio.name,
            "description": portfolio.description,
            "currency": portfolio.currency,
            "holding_count": len(portfolio.holdings),
            "created_at": portfolio.created_at,
            "updated_at": portfolio.updated_at
        }

    @staticmethod
    def serialize_holding(holding):

        invested = (
            holding.quantity *
            holding.purchase_price
        )

        return {
            "id": holding.id,
            "portfolio_id": holding.portfolio_id,
            "symbol": holding.symbol,
            "quantity": float(holding.quantity),
            "purchase_price": float(
                holding.purchase_price
            ),
            "purchase_date": holding.purchase_date,
            "invested_amount": float(invested),
            "created_at": holding.created_at,
            "updated_at": holding.updated_at
        }

    @staticmethod
    def commit(db):

        try:

            db.commit()

        except IntegrityError as exc:

            db.rollback()

            raise PortfolioConflict(
                "Database constraint violation"
            ) from exc

        except Exception:

            db.rollback()
            raise

    def find_portfolio(
        self,
        db: Session,
        portfolio_id: int
    ):

        portfolio = db.query(Portfolio).filter(Portfolio.id == portfolio_id, Portfolio.owner_id == owner_id(db)).first()

        if portfolio is None:

            raise PortfolioNotFound(
                f"Portfolio {portfolio_id} not found"
            )

        return portfolio

    def find_holding(
        self,
        db: Session,
        portfolio_id: int,
        holding_id: int
    ):

        holding = (
            db.query(PortfolioHolding)
            .join(Portfolio, Portfolio.id == PortfolioHolding.portfolio_id)
            .filter(Portfolio.owner_id == owner_id(db))
            .filter(
                PortfolioHolding.id == holding_id,
                PortfolioHolding.portfolio_id
                == portfolio_id
            )
            .first()
        )

        if holding is None:

            raise PortfolioNotFound(
                f"Holding {holding_id} not found"
            )

        return holding

    def validate_symbol(self, symbol):

        symbol = symbol.strip().upper()

        if not re.fullmatch(
            r"[A-Z0-9.^=_-]{1,30}",
            symbol
        ):

            raise PortfolioError(
                "Invalid stock symbol"
            )

        return symbol

    def validate_currency(self, currency):

        currency = currency.strip().upper()

        if currency not in self.SUPPORTED_CURRENCIES:

            raise PortfolioError(
                "Supported currencies are INR and USD"
            )

        return currency

    def validate_stock_currency(
        self,
        symbol,
        portfolio_currency
    ):

        # Verify the currency using provider metadata.
        company = market_service.get_company_info(
            symbol
        )

        currency = company.get("currency")

        if not currency:

            # NSE and BSE listings use INR.
            if symbol.endswith((".NS", ".BO")):
                currency = "INR"

            else:
                raise PortfolioError(
                    f"Unable to verify currency for {symbol}"
                )

        currency = str(currency).upper()

        if currency != portfolio_currency:

            raise PortfolioError(
                f"{symbol} uses {currency}, "
                f"but portfolio uses {portfolio_currency}"
            )

        return company

    def validate_holding(
        self,
        quantity,
        purchase_price,
        purchase_date
    ):

        quantity = self.to_decimal(quantity)

        purchase_price = self.to_decimal(
            purchase_price
        )

        if quantity <= 0:

            raise PortfolioError(
                "Quantity must be greater than zero"
            )

        if purchase_price <= 0:

            raise PortfolioError(
                "Purchase price must be greater than zero"
            )

        for value in (quantity, purchase_price):

            if value >= Decimal("100000000000000"):

                raise PortfolioError(
                    "Numeric value exceeds supported range"
                )

            if value != value.quantize(
                Decimal("0.000001")
            ):

                raise PortfolioError(
                    "Maximum six decimal places allowed"
                )

        if not isinstance(purchase_date, date):

            raise PortfolioError(
                "Invalid purchase date"
            )

        if purchase_date > date.today():

            raise PortfolioError(
                "Purchase date cannot be in the future"
            )

        return quantity, purchase_price

    # ---------------------------------------
    # PORTFOLIO MANAGEMENT
    # ---------------------------------------

    def create_portfolio(
        self,
        db: Session,
        name: str,
        description=None,
        currency="INR"
    ):

        name = name.strip()

        if not name or len(name) > 100:

            raise PortfolioError(
                "Portfolio name must contain 1-100 characters"
            )

        currency = self.validate_currency(currency)

        existing = (
            db.query(Portfolio)
            .filter(Portfolio.owner_id == owner_id(db), Portfolio.name == name)
            .first()
        )

        if existing:

            raise PortfolioConflict(
                "Portfolio name already exists"
            )

        portfolio = Portfolio(
            owner_id=owner_id(db),
            name=name,
            description=description,
            currency=currency
        )

        db.add(portfolio)

        self.commit(db)

        db.refresh(portfolio)

        return self.serialize_portfolio(
            portfolio
        )

    def get_all_portfolios(self, db: Session):

        portfolios = (
            db.query(Portfolio)
            .filter(Portfolio.owner_id == owner_id(db))
            .order_by(Portfolio.id.desc())
            .all()
        )

        return {
            "total": len(portfolios),
            "portfolios": [
                self.serialize_portfolio(portfolio)
                for portfolio in portfolios
            ]
        }

    def get_portfolio(
        self,
        db: Session,
        portfolio_id: int
    ):

        portfolio = self.find_portfolio(
            db,
            portfolio_id
        )

        result = self.serialize_portfolio(
            portfolio
        )

        result["holdings"] = [
            self.serialize_holding(holding)
            for holding in portfolio.holdings
        ]

        return result

    def update_portfolio(
        self,
        db: Session,
        portfolio_id: int,
        updates: dict
    ):

        portfolio = self.find_portfolio(
            db,
            portfolio_id
        )

        if "name" in updates:

            if not isinstance(updates["name"], str):

                raise PortfolioError(
                    "Portfolio name is required"
                )

            name = updates["name"].strip()

            if not name or len(name) > 100:

                raise PortfolioError(
                    "Invalid portfolio name"
                )

            existing = (
                db.query(Portfolio)
                .filter(
                    Portfolio.owner_id == owner_id(db),
                    Portfolio.name == name,
                    Portfolio.id != portfolio_id
                )
                .first()
            )

            if existing:

                raise PortfolioConflict(
                    "Portfolio name already exists"
                )

            portfolio.name = name

        if "description" in updates:

            portfolio.description = updates[
                "description"
            ]

        if "currency" in updates:

            if not isinstance(
                updates["currency"], str
            ):

                raise PortfolioError(
                    "Currency is required"
                )

            currency = self.validate_currency(
                updates["currency"]
            )

            if (
                currency != portfolio.currency
                and portfolio.holdings
            ):

                raise PortfolioError(
                    "Cannot change currency while "
                    "portfolio contains holdings"
                )

            portfolio.currency = currency

        self.commit(db)

        db.refresh(portfolio)

        return self.serialize_portfolio(
            portfolio
        )

    def delete_portfolio(
        self,
        db: Session,
        portfolio_id: int
    ):

        portfolio = self.find_portfolio(
            db,
            portfolio_id
        )

        db.delete(portfolio)

        self.commit(db)

        return {
            "status": "deleted",
            "portfolio_id": portfolio_id
        }

    # ---------------------------------------
    # HOLDINGS MANAGEMENT
    # ---------------------------------------

    def add_holding(
        self,
        db: Session,
        portfolio_id: int,
        symbol: str,
        quantity,
        purchase_price,
        purchase_date
    ):

        portfolio = self.find_portfolio(
            db,
            portfolio_id
        )

        symbol = self.validate_symbol(symbol)

        quantity, purchase_price = (
            self.validate_holding(
                quantity,
                purchase_price,
                purchase_date
            )
        )

        self.validate_stock_currency(
            symbol,
            portfolio.currency
        )

        quote = market_service.get_quote(symbol)

        price = self.to_decimal(
            quote.get("price")
        )

        if price <= 0:

            raise PortfolioError(
                f"No valid market price for {symbol}"
            )

        holding = PortfolioHolding(
            portfolio_id=portfolio_id,
            symbol=symbol,
            quantity=quantity,
            purchase_price=purchase_price,
            purchase_date=purchase_date
        )

        db.add(holding)

        self.commit(db)

        db.refresh(holding)

        return self.serialize_holding(holding)

    def update_holding(
        self,
        db: Session,
        portfolio_id: int,
        holding_id: int,
        updates: dict
    ):

        portfolio = self.find_portfolio(
            db,
            portfolio_id
        )

        holding = self.find_holding(
            db,
            portfolio_id,
            holding_id
        )

        symbol = updates.get(
            "symbol",
            holding.symbol
        )

        if not isinstance(symbol, str):

            raise PortfolioError(
                "Stock symbol is required"
            )

        symbol = self.validate_symbol(symbol)

        quantity = updates.get(
            "quantity",
            holding.quantity
        )

        purchase_price = updates.get(
            "purchase_price",
            holding.purchase_price
        )

        purchase_date = updates.get(
            "purchase_date",
            holding.purchase_date
        )

        quantity, purchase_price = (
            self.validate_holding(
                quantity,
                purchase_price,
                purchase_date
            )
        )

        if symbol != holding.symbol:

            self.validate_stock_currency(
                symbol,
                portfolio.currency
            )

            quote = market_service.get_quote(
                symbol
            )

            if self.to_decimal(
                quote.get("price")
            ) <= 0:

                raise PortfolioError(
                    "Invalid market price"
                )

        holding.symbol = symbol
        holding.quantity = quantity
        holding.purchase_price = purchase_price
        holding.purchase_date = purchase_date

        self.commit(db)

        db.refresh(holding)

        return self.serialize_holding(holding)

    def remove_holding(
        self,
        db: Session,
        portfolio_id: int,
        holding_id: int
    ):

        holding = self.find_holding(
            db,
            portfolio_id,
            holding_id
        )

        db.delete(holding)

        self.commit(db)

        return {
            "status": "deleted",
            "portfolio_id": portfolio_id,
            "holding_id": holding_id
        }

    # ---------------------------------------
    # MARKET VALUATION
    # ---------------------------------------

    def get_analytics(
        self,
        db: Session,
        portfolio_id: int
    ):

        portfolio = self.find_portfolio(
            db,
            portfolio_id
        )

        total_invested = Decimal("0")
        valued_investment = Decimal("0")
        total_current_value = Decimal("0")

        holdings = []
        unavailable = []

        stock_allocation = {}
        sector_allocation = {}

        quote_cache = {}
        company_cache = {}

        for holding in portfolio.holdings:

            symbol = holding.symbol

            quantity = holding.quantity

            invested = (
                quantity *
                holding.purchase_price
            )

            total_invested += invested

            result = self.serialize_holding(
                holding
            )

            try:

                if symbol not in company_cache:

                    company_cache[symbol] = (
                        self.validate_stock_currency(
                            symbol,
                            portfolio.currency
                        )
                    )

                company = company_cache[symbol]

                if symbol not in quote_cache:

                    quote_cache[symbol] = (
                        market_service.get_quote(
                            symbol
                        )
                    )

                quote = quote_cache[symbol]

                current_price = self.to_decimal(
                    quote.get("price")
                )

                if current_price <= 0:

                    raise PortfolioError(
                        "Invalid market price"
                    )

                current_value = (
                    quantity * current_price
                )

                profit_loss = (
                    current_value - invested
                )

                return_percent = (
                    profit_loss / invested * 100
                )

                sector = (
                    company.get("sector")
                    or "Unknown"
                )

                total_current_value += current_value

                valued_investment += invested

                stock_allocation[symbol] = (
                    stock_allocation.get(
                        symbol,
                        Decimal("0")
                    ) + current_value
                )

                sector_allocation[sector] = (
                    sector_allocation.get(
                        sector,
                        Decimal("0")
                    ) + current_value
                )

                result.update({

                    "company_name": company.get(
                        "company_name",
                        symbol
                    ),

                    "sector": sector,

                    "current_price": float(
                        current_price
                    ),

                    "current_value": float(
                        current_value
                    ),

                    "profit_loss": float(
                        profit_loss
                    ),

                    "return_percent": float(
                        return_percent
                    ),

                    "daily_change_percent": quote.get(
                        "change_percent"
                    ),

                    "price_date": quote.get("date"),

                    "price_type": quote.get(
                        "price_type"
                    ),

                    "status": "available"

                })

            except (
                MarketDataError,
                PortfolioError
            ) as exc:

                unavailable.append({
                    "symbol": symbol,
                    "holding_id": holding.id,
                    "error": str(exc)
                })

                result.update({
                    "current_price": None,
                    "current_value": None,
                    "profit_loss": None,
                    "return_percent": None,
                    "daily_change_percent": None,
                    "status": "unavailable"
                })

            holdings.append(result)

        valued_profit_loss = (
            total_current_value -
            valued_investment
        )

        valued_return = (

            valued_profit_loss /
            valued_investment * 100

            if valued_investment > 0

            else None
        )

        complete = len(unavailable) == 0

        for holding in holdings:

            current_value = holding.get(
                "current_value"
            )

            holding["allocation_percent"] = (

                float(
                    self.to_decimal(current_value)
                    / total_current_value * 100
                )

                if (
                    current_value is not None
                    and total_current_value > 0
                )

                else None
            )

        stock_distribution = [

            {
                "symbol": symbol,
                "value": float(value),
                "allocation_percent": float(
                    value / total_current_value * 100
                )
            }

            for symbol, value in sorted(
                stock_allocation.items(),
                key=lambda item: item[1],
                reverse=True
            )

            if total_current_value > 0

        ]

        sector_distribution = [

            {
                "sector": sector,
                "value": float(value),
                "allocation_percent": float(
                    value / total_current_value * 100
                )
            }

            for sector, value in sorted(
                sector_allocation.items(),
                key=lambda item: item[1],
                reverse=True
            )

            if total_current_value > 0

        ]

        available_holdings = [

            holding

            for holding in holdings

            if holding["status"] == "available"

        ]

        best_performer = max(

            available_holdings,

            key=lambda item: item[
                "return_percent"
            ],

            default=None

        )

        worst_performer = min(

            available_holdings,

            key=lambda item: item[
                "return_percent"
            ],

            default=None

        )

        return {

            "status": (
                "complete"
                if complete
                else "partial"
            ),

            "portfolio": self.serialize_portfolio(
                portfolio
            ),

            "summary": {

                "currency": portfolio.currency,

                "total_invested": float(
                    total_invested
                ),

                "current_value": (
                    float(total_current_value)
                    if complete else None
                ),

                "total_profit_loss": (
                    float(valued_profit_loss)
                    if complete else None
                ),

                "return_percent": (
                    float(valued_return)
                    if complete and valued_return is not None
                    else None
                ),

                "valued_investment": float(
                    valued_investment
                ),

                "valued_current_value": float(
                    total_current_value
                ),

                "valued_profit_loss": float(
                    valued_profit_loss
                ),

                "valued_return_percent": (
                    float(valued_return)
                    if valued_return is not None
                    else None
                ),

                "total_holdings": len(holdings),

                "valued_holdings": len(
                    available_holdings
                ),

                "unavailable_holdings": len(
                    unavailable
                ),

                "profitable_holdings": sum(

                    1

                    for item in available_holdings

                    if item["profit_loss"] > 0

                ),

                "loss_making_holdings": sum(

                    1

                    for item in available_holdings

                    if item["profit_loss"] < 0

                )

            },

            "holdings": holdings,

            "stock_allocation": stock_distribution,

            "sector_allocation": sector_distribution,

            "allocation_basis": "Valued holdings only",

            "best_performer": best_performer,

            "worst_performer": worst_performer,

            "unavailable": unavailable,

            "valuation_method": (
                "Latest available daily closing prices"
            ),

            "return_method": (
                "Unrealized price return excluding "
                "dividends, fees and taxes"
            ),

            "source": "Yahoo Finance"

        }


portfolio_service = PortfolioService()
