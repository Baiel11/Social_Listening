"""App Store catalog, observations and collector run history."""
from alembic import op
import sqlalchemy as sa

revision = "002"
down_revision = "001"


def upgrade():
    def col(name, kind, **kw):
        return sa.Column(name, kind, nullable=False, **kw)

    def stamp(name):
        return col(name, sa.DateTime(timezone=True), server_default=sa.func.now())

    op.create_table("applications",
        sa.Column("app_id", sa.BigInteger, primary_key=True, autoincrement=False),
        sa.Column("storefront", sa.String(2), primary_key=True),
        col("name", sa.Text), col("publisher", sa.Text), col("bundle_id", sa.Text),
        col("url", sa.Text), stamp("updated_at"))
    op.create_table("app_snapshots",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer, "sqlite"), primary_key=True),
        col("app_id", sa.BigInteger), col("storefront", sa.String(2)), col("version", sa.Text),
        sa.Column("rating", sa.Numeric(10, 8)), sa.Column("rating_count", sa.BigInteger),
        sa.Column("version_rating", sa.Numeric(10, 8)), sa.Column("version_rating_count", sa.BigInteger),
        stamp("collected_at"), sa.ForeignKeyConstraint(
            ["app_id", "storefront"], ["applications.app_id", "applications.storefront"]))
    op.create_table("job_runs", sa.Column("id", sa.Integer, primary_key=True),
        col("platform", sa.String(32)), stamp("started_at"),
        sa.Column("finished_at", sa.DateTime(timezone=True)), sa.Column("exit_code", sa.Integer))


def downgrade():
    for table in ("job_runs", "app_snapshots", "applications"):
        op.drop_table(table)
