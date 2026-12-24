"""Offline migration, catalog and job isolation checks with fictional data."""
import unittest
from decimal import Decimal
from unittest.mock import Mock, patch

from sqlalchemy import create_engine, select, text

from src.collectors import appstore
from src.core.models import AppSnapshot
from src.main import execute


def response(identifier=123):
    result = Mock(status_code=200)
    result.json.return_value = {"results": [{
        "wrapperType": "software", "trackId": identifier, "trackName": "Example",
        "bundleId": "org.example", "trackViewUrl": "https://apps.apple.com/kg/app/id123",
        "version": "1.0", "sellerName": "Example Ltd", "averageUserRating": Decimal("4.6789"),
        "userRatingCount": 20, "userRatingCountForCurrentVersion": 0,
    }]}
    return result


@patch.dict("os.environ", APPSTORE_IDS="123,https://apps.apple.com/kg/app/example/id123?x=1",
            APPSTORE_COUNTRY="kg", YOUTUBE_CHANNEL="")
class AppStoreTest(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")

    @patch("requests.Session.get")
    def test_failed_youtube_then_two_apple_runs(self, get):
        get.return_value = response()
        with self.assertLogs(level="ERROR"):
            self.assertEqual(execute("youtube", self.engine), 1)
        for _ in range(2):
            self.assertEqual(execute("appstore", self.engine), 0)
        self.assertEqual(get.call_count, 2)
        self.assertEqual(get.call_args.kwargs["params"], {"country": "kg", "id": 123})
        with self.engine.connect() as conn:
            self.assertEqual(conn.scalar(text("SELECT count(*) FROM applications")), 1)
            self.assertEqual(conn.execute(select(AppSnapshot.rating, AppSnapshot.version_rating,
                                                 AppSnapshot.version_rating_count)).all(),
                             [(Decimal("4.6789"), None, 0)] * 2)
            self.assertEqual(conn.scalars(text("SELECT exit_code FROM job_runs ORDER BY id")).all(), [1, 0, 0])

    @patch.dict("os.environ", APPSTORE_IDS="456,123")
    @patch("src.collectors.appstore.time.sleep")
    @patch("requests.Session.get")
    def test_unavailable_app_does_not_skip_next(self, get, sleep):
        missing = Mock(status_code=200)
        missing.json.return_value = {"results": []}
        get.side_effect = [missing, response()]
        with self.assertLogs(level="WARNING"):
            self.assertEqual(execute("appstore", self.engine), 1)
        with self.engine.connect() as conn:
            self.assertEqual(conn.scalar(text("SELECT count(*) FROM app_snapshots")), 1)

    def test_reject_unrelated_links(self):
        with self.assertRaises(ValueError):
            appstore.app_id("https://example.com/kg/app/id123")
