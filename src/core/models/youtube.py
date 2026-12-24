from datetime import datetime

from sqlalchemy import (BigInteger, CheckConstraint, DateTime, ForeignKeyConstraint,
                        Integer, String, Text, UniqueConstraint, func)
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, Entity


class Account(Entity, Base):
    __tablename__ = "accounts"
    title: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)


class Post(Entity, Base):
    __tablename__ = "posts"
    __table_args__ = (
        ForeignKeyConstraint(["platform", "account_id"], ["accounts.platform", "accounts.external_id"],
                             name="fk_posts_account"),
    )
    account_id: Mapped[str] = mapped_column(String(128), index=True)
    title: Mapped[str] = mapped_column(Text)
    text: Mapped[str] = mapped_column(Text)
    url: Mapped[str] = mapped_column(Text)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Comment(Entity, Base):
    __tablename__ = "comments"
    __table_args__ = (
        ForeignKeyConstraint(["platform", "post_id"], ["posts.platform", "posts.external_id"],
                             name="fk_comments_post"),
        UniqueConstraint("platform", "post_id", "external_id", name="uq_comments_thread"),
        ForeignKeyConstraint(["platform", "post_id", "parent_id"],
                             ["comments.platform", "comments.post_id", "comments.external_id"],
                             name="fk_comments_parent"),
        CheckConstraint("parent_id <> external_id", name="ck_comment_not_self"),
    )
    post_id: Mapped[str] = mapped_column(String(128), index=True)
    parent_id: Mapped[str | None] = mapped_column(String(128))
    author: Mapped[str] = mapped_column(Text, default="")  # legacy column, omit names on new inserts
    text: Mapped[str] = mapped_column(Text)
    published_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Metric(Base):
    """Append-only snapshots: every run adds a point in time."""

    __tablename__ = "metrics"
    __table_args__ = (
        CheckConstraint("value >= 0", name="ck_metric_nonnegative"),
        CheckConstraint("entity_type IN ('account','post','comment')", name="ck_metric_entity"),
    )
    id: Mapped[int] = mapped_column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True)
    platform: Mapped[str] = mapped_column(String(32))
    entity_type: Mapped[str] = mapped_column(String(16))
    external_id: Mapped[str] = mapped_column(String(128), index=True)
    name: Mapped[str] = mapped_column(String(32))
    value: Mapped[int] = mapped_column(BigInteger)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
