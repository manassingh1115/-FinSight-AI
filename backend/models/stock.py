
from sqlalchemy import (
    Column,
    Integer,
    BigInteger,
    String,
    Float,
    Date,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    Index,
    func
)

from sqlalchemy.orm import relationship

from backend.database.connection import Base


class Stock(Base):

    __tablename__ = "stocks"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    symbol = Column(
        String(30),
        unique=True,
        nullable=False,
        index=True
    )

    company_name = Column(
        String(255),
        nullable=True
    )

    exchange = Column(String(50))
    sector = Column(String(100))
    industry = Column(String(150))
    currency = Column(String(10))
    country = Column(String(100))
    website = Column(String(500))

    market_cap = Column(BigInteger)
    pe_ratio = Column(Float)
    eps = Column(Float)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    historical_prices = relationship(
        "HistoricalPrice",
        back_populates="stock",
        cascade="all, delete-orphan"
    )

    watchlist_items = relationship(
        "WatchlistItem",
        back_populates="stock",
        cascade="all, delete-orphan"
    )


class HistoricalPrice(Base):

    __tablename__ = "historical_prices"

    id = Column(
        Integer,
        primary_key=True
    )

    stock_id = Column(
        Integer,
        ForeignKey(
            "stocks.id",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    date = Column(
        Date,
        nullable=False
    )

    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float, nullable=False)
    adjusted_close = Column(Float)
    volume = Column(BigInteger)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    stock = relationship(
        "Stock",
        back_populates="historical_prices"
    )

    __table_args__ = (
        UniqueConstraint(
            "stock_id",
            "date",
            name="uq_stock_date"
        ),
        Index(
            "idx_historical_stock_date",
            "stock_id",
            "date"
        ),
    )
