from sqlalchemy import (
    Column,
    Integer,
    String,
    Text,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    func
)

from sqlalchemy.orm import relationship

from backend.database.connection import Base


class Watchlist(Base):

    __tablename__ = "watchlists"
    __table_args__ = (UniqueConstraint("owner_id", "name", name="uq_watchlists_owner_name"),)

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

    items = relationship(
        "WatchlistItem",
        back_populates="watchlist",
        cascade="all, delete-orphan"
    )


class WatchlistItem(Base):

    __tablename__ = "watchlist_items"

    id = Column(
        Integer,
        primary_key=True
    )

    watchlist_id = Column(
        Integer,
        ForeignKey(
            "watchlists.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    stock_id = Column(
        Integer,
        ForeignKey(
            "stocks.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    added_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    watchlist = relationship(
        "Watchlist",
        back_populates="items"
    )

    stock = relationship(
        "Stock",
        back_populates="watchlist_items"
    )

    __table_args__ = (
        UniqueConstraint(
            "watchlist_id",
            "stock_id",
            name="uq_watchlist_stock"
        ),
    )
