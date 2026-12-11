from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    Numeric,
    Date,
    DateTime,
    ForeignKey,
    CheckConstraint,
    UniqueConstraint,
    func
)

from sqlalchemy.orm import relationship

from backend.database.connection import Base


class Portfolio(Base):

    __tablename__ = "portfolios"

    __table_args__ = (
        UniqueConstraint(
            "owner_id", "name",
            name="uq_portfolios_owner_name"
        ),
    )

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    owner_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)

    name = Column(
        String(100),
        nullable=False
    )

    description = Column(
        Text,
        nullable=True
    )

    currency = Column(
        String(3),
        nullable=False,
        default="INR",
        server_default="INR"
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )

    holdings = relationship(
        "PortfolioHolding",
        back_populates="portfolio",
        cascade="all, delete-orphan",
        passive_deletes=True
    )


class PortfolioHolding(Base):

    __tablename__ = "portfolio_holdings"

    __table_args__ = (

        CheckConstraint(
            "quantity > 0",
            name="ck_holding_quantity_positive"
        ),

        CheckConstraint(
            "purchase_price > 0",
            name="ck_holding_price_positive"
        ),

    )

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    portfolio_id = Column(
        Integer,
        ForeignKey(
            "portfolios.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    symbol = Column(
        String(30),
        nullable=False,
        index=True
    )

    quantity = Column(
        Numeric(20, 6),
        nullable=False
    )

    purchase_price = Column(
        Numeric(20, 6),
        nullable=False
    )

    purchase_date = Column(
        Date,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now()
    )

    portfolio = relationship(
        "Portfolio",
        back_populates="holdings"
    )

    @property
    def invested_amount(self):

        return self.quantity * self.purchase_price
