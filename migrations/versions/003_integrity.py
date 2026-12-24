"""Enforce same-platform relationships and valid observations."""
from alembic import op
import sqlalchemy as sa

revision = "003"
down_revision = "002"

checks = {
    "metrics": {
        "ck_metric_nonnegative": "value >= 0",
        "ck_metric_entity": "entity_type IN ('account','post','comment')",
    },
    "app_snapshots": {
        "ck_rating": "rating BETWEEN 0 AND 5",
        "ck_version_rating": "version_rating BETWEEN 0 AND 5",
        "ck_rating_count": "rating_count >= 0",
        "ck_version_rating_count": "version_rating_count >= 0",
    },
}


def upgrade():
    with op.batch_alter_table("posts") as b:
        b.create_foreign_key("fk_posts_account", "accounts",
                             ["platform", "account_id"], ["platform", "external_id"])
    with op.batch_alter_table("comments") as b:
        b.create_foreign_key("fk_comments_post", "posts",
                             ["platform", "post_id"], ["platform", "external_id"])
        # A reply must reference a comment on the same platform AND video.
        b.create_unique_constraint("uq_comments_thread", ["platform", "post_id", "external_id"])
        b.create_foreign_key("fk_comments_parent", "comments",
                             ["platform", "post_id", "parent_id"], ["platform", "post_id", "external_id"])
        b.create_check_constraint("ck_comment_not_self", "parent_id <> external_id")
    for table, rules in checks.items():
        with op.batch_alter_table(table) as b:
            if table == "metrics" and op.get_bind().dialect.name == "sqlite":
                # SQLite generates row IDs only for an INTEGER primary key.
                b.alter_column("id", type_=sa.Integer())
            for name, condition in rules.items():
                b.create_check_constraint(name, condition)
    op.create_index("ix_app_history", "app_snapshots", ["app_id", "storefront", "collected_at"])


def downgrade():
    op.drop_index("ix_app_history", table_name="app_snapshots")
    for table, rules in checks.items():
        with op.batch_alter_table(table) as b:
            if table == "metrics" and op.get_bind().dialect.name == "sqlite":
                b.alter_column("id", type_=sa.BigInteger())
            for name in rules:
                b.drop_constraint(name, type_="check")
    with op.batch_alter_table("comments") as b:
        b.drop_constraint("fk_comments_parent", type_="foreignkey")
        b.drop_constraint("uq_comments_thread", type_="unique")
        b.drop_constraint("fk_comments_post", type_="foreignkey")
        b.drop_constraint("ck_comment_not_self", type_="check")
    with op.batch_alter_table("posts") as b:
        b.drop_constraint("fk_posts_account", type_="foreignkey")
