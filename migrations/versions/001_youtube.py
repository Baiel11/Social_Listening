"""Create or adopt the original YouTube schema without modifying existing rows."""
from alembic import op
import sqlalchemy as sa

revision = "001"
down_revision = None


def upgrade():
    schema = sa.MetaData()
    timestamp = sa.DateTime(timezone=True)

    def entity(name, *fields):
        sa.Table(name, schema,
                 sa.Column("platform", sa.String(32), primary_key=True),
                 sa.Column("external_id", sa.String(128), primary_key=True),
                 sa.Column("updated_at", timestamp, nullable=False, server_default=sa.func.now()),
                 *fields)

    def field(name, kind=sa.Text, **kw):
        return sa.Column(name, kind, nullable=False, **kw)

    entity("accounts", field("title"), field("url"))
    entity("posts", field("account_id", sa.String(128), index=True),
           field("title"), field("text"), field("url"), field("published_at", timestamp))
    entity("comments", field("post_id", sa.String(128), index=True),
           sa.Column("parent_id", sa.String(128)), field("author"), field("text"),
           field("published_at", timestamp))
    sa.Table("metrics", schema, sa.Column("id", sa.BigInteger, primary_key=True),
             field("platform", sa.String(32)), field("entity_type", sa.String(16)),
             field("external_id", sa.String(128), index=True), field("name", sa.String(32)),
             field("value", sa.BigInteger), field("collected_at", timestamp, server_default=sa.func.now()))
    conn = op.get_bind()
    schema.create_all(conn, checkfirst=True)
    inspector = sa.inspect(conn)
    for table in schema.tables.values():
        columns = {c["name"] for c in inspector.get_columns(table.name)}
        pk = inspector.get_pk_constraint(table.name)["constrained_columns"]
        if not set(table.c.keys()) <= columns or set(pk) != set(table.primary_key.columns.keys()):
            raise RuntimeError(f"Unexpected existing schema for {table.name}")


def downgrade():
    raise RuntimeError("Refusing to remove pre-existing YouTube tables")
