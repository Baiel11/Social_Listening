from decimal import Decimal
from datetime import datetime

from sqlalchemy import (BigInteger, CheckConstraint, DateTime, ForeignKeyConstraint,
                        Index, Integer, Numeric, String, Text, func)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base


class Application(Base):
    __tablename__ = "applications"
    app_id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    storefront: Mapped[str] = mapped_column(String(2), primary_key=True)
    name: Mapped[str] = mapped_column(Text)
    publisher: Mapped[str] = mapped_column(Text)
    bundle_id: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AppSnapshot(Base):
    __tablename__ = "app_snapshots"
    __table_args__ = (
        ForeignKeyConstraint(["app_id", "storefront"], ["applications.app_id", "applications.storefront"]),
        CheckConstraint("rating BETWEEN 0 AND 5", name="ck_rating"),
        CheckConstraint("version_rating BETWEEN 0 AND 5", name="ck_version_rating"),
        CheckConstraint("rating_count >= 0", name="ck_rating_count"),
        CheckConstraint("version_rating_count >= 0", name="ck_version_rating_count"),
        Index("ix_app_history", "app_id", "storefront", "collected_at"),
    )
    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True)
    app_id: Mapped[int] = mapped_column(BigInteger)
    storefront: Mapped[str] = mapped_column(String(2))
    version: Mapped[str] = mapped_column(Text)
    rating: Mapped[Decimal | None] = mapped_column(Numeric(10, 8))
    rating_count: Mapped[int | None] = mapped_column(BigInteger)
    version_rating: Mapped[Decimal | None] = mapped_column(Numeric(10, 8))
    version_rating_count: Mapped[int | None] = mapped_column(BigInteger)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
