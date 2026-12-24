"""Exercise the same Alembic chain used by both jobs."""
import unittest
from datetime import datetime, timezone

from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, insert, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.core.db import upsert

from src.core.models import Account, Application, AppSnapshot, Base, Comment, Post
from src.main import migrate


class DatabaseTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        self.addCleanup(self.engine.dispose)

    def test_upgrade_preserves_unversioned_and_002_data(self):
        cfg = Config("alembic.ini")
        with self.engine.begin() as db:
            cfg.attributes["connection"] = db
            command.upgrade(cfg, "001")
            db.exec_driver_sql("DROP TABLE alembic_version")
            db.execute(insert(Account), dict(platform="youtube", external_id="a", title="", url=""))
            command.upgrade(cfg, "002")
            db.execute(insert(Application), dict(app_id=1, storefront="kg", name="Demo",
                                                 publisher="Demo", url="", bundle_id="demo"))
            db.execute(insert(AppSnapshot), dict(app_id=1, storefront="kg", version="1", rating=4.6))
        migrate(self.engine)
        migrate(self.engine)
        with self.engine.connect() as db:
            self.assertEqual(db.scalar(text("SELECT count(*) FROM accounts")), 1)
            self.assertEqual(db.scalar(text("SELECT count(*) FROM app_snapshots")), 1)
            self.assertEqual(db.scalar(text("SELECT version_num FROM alembic_version")), "003")
            self.assertEqual(compare_metadata(MigrationContext.configure(db), Base.metadata), [])

    def test_reply_cannot_cross_videos(self):
        migrate(self.engine)
        row = dict(platform="youtube", text="", published_at=datetime.now(timezone.utc))
        with self.engine.begin() as db:
            db.exec_driver_sql("PRAGMA foreign_keys=ON")
            db.execute(insert(Account), dict(platform="youtube", external_id="a", title="", url=""))
            for video in ("v1", "v2"):
                db.execute(insert(Post), dict(row, external_id=video, account_id="a", title="", url=""))
            db.execute(insert(Comment), dict(row, post_id="v1", external_id="parent"))
        with self.assertRaises(IntegrityError), self.engine.begin() as db:
            db.execute(insert(Comment), dict(row, post_id="v2", external_id="reply", parent_id="parent"))

    def test_invalid_snapshot_rolls_back_application(self):
        migrate(self.engine)
        for invalid in ({"rating": 6}, {"rating_count": -1}):
            with self.assertRaises(IntegrityError), self.engine.begin() as db:
                db.execute(insert(Application), dict(app_id=1, storefront="kg", name="Demo",
                                                     publisher="Demo", url="", bundle_id="demo"))
                db.execute(insert(AppSnapshot), dict(app_id=1, storefront="kg", version="1", **invalid))
        with self.engine.connect() as db:
            self.assertEqual(db.scalar(text("SELECT count(*) FROM applications")), 0)

    def test_upsert_only_updates_changed_fields(self):
        migrate(self.engine)
        row = dict(platform="youtube", external_id="a", title="first", url="example")
        with Session(self.engine) as session, session.begin():
            upsert(session, Account, row)
            session.execute(text("UPDATE accounts SET updated_at = '2001-01-01 00:00:00'"))
            upsert(session, Account, row)
            self.assertEqual(session.scalar(text("SELECT updated_at FROM accounts")), "2001-01-01 00:00:00")
            upsert(session, Account, dict(row, title="second"))
            self.assertEqual(session.scalar(text("SELECT count(*) FROM accounts")), 1)
            self.assertEqual(session.scalar(text("SELECT title FROM accounts")), "second")
