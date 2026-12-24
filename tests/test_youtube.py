"""Offline smoke test with synthetic YouTube responses."""
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine, text

from src import pipeline
from src.main import migrate
from src.collectors.youtube import YouTubeCollector

STAMP = "2026-01-01T00:00:00Z"


def fake_get(resource, **params):
    if resource == "channels":
        channel = params.get("id", "UCfake")
        item = {"id": channel, "snippet": {"title": "fake"}, "statistics": {"viewCount": "9"},
                "contentDetails": {"relatedPlaylists": {"uploads": channel}}}
    elif resource == "playlistItems":
        item = {"contentDetails": {"videoId": "v" + params["playlistId"]}}
    elif resource == "videos":
        item = {"id": params["id"], "snippet": {"title": "fake", "publishedAt": STAMP},
                "statistics": {"viewCount": "3"}}
    elif resource == "commentThreads":
        top = {"id": "t" + params["videoId"], "snippet": {"publishedAt": STAMP}}
        item = {"snippet": {"topLevelComment": top, "totalReplyCount": 1}}
    elif resource == "comments":
        item = {"id": "r" + params["parentId"], "snippet": {"publishedAt": STAMP}}
    else:
        raise AssertionError(resource)
    return {"items": [item]}


class YouTubeTest(unittest.TestCase):
    @patch.dict("os.environ", YOUTUBE_API_KEY="fake", YOUTUBE_CHANNEL="@fake", MAX_VIDEOS="1")
    def test_repeat(self):
        self.check_runs(1)

    @patch.dict("os.environ", YOUTUBE_API_KEY="fake", MAX_VIDEOS="1",
                YOUTUBE_CHANNEL="@fake, https://youtube.com/channel/UCother,UCfake")
    def test_two_channels_and_duplicate_alias(self):
        self.check_runs(2)

    def check_runs(self, channels):
        engine = create_engine("sqlite://")
        migrate(engine)
        with engine.connect() as db:
            db.exec_driver_sql("PRAGMA foreign_keys=ON")
        with patch.object(YouTubeCollector, "_get", side_effect=fake_get):
            for n in (1, 2):
                pipeline.run("youtube", engine)
                with engine.connect() as db:
                    counts = [db.scalar(text(f"SELECT count(*) FROM {table}"))
                              for table in ("accounts", "posts", "comments", "metrics")]
                    self.assertEqual(counts, [channels, channels, 2 * channels, 2 * n * channels])
                    self.assertEqual(db.scalar(text(
                        "SELECT count(*) FROM posts WHERE external_id = 'v' || account_id"
                    )), channels)

    @patch.dict("os.environ", YOUTUBE_API_KEY="fake", YOUTUBE_CHANNEL="@fake", MAX_VIDEOS="1")
    @patch("src.collectors.youtube.time.sleep")
    def test_connection_retries_are_bounded(self, sleep):
        import requests
        collector = YouTubeCollector()
        with patch.object(collector.http, "get", side_effect=requests.Timeout) as get:
            with self.assertRaisesRegex(RuntimeError, "connection failed"):
                collector.fetch_account()
            self.assertEqual(get.call_count, 4)
            self.assertEqual(sleep.call_count, 3)

    @patch.dict("os.environ", YOUTUBE_API_KEY="fake", MAX_VIDEOS="1")
    def test_channel_lookup(self):
        for value, expected in [
            ("https://www.youtube.com/channel/UCfake", {"id": "UCfake"}),
            ("UCfake", {"id": "UCfake"}),
            ("https://youtube.com/@fake/videos?x=1", {"forHandle": "@fake"}),
            ("@fake", {"forHandle": "@fake"}),
        ]:
            with self.subTest(value=value), patch.dict("os.environ", YOUTUBE_CHANNEL=value), \
                 patch.object(YouTubeCollector, "_get", side_effect=fake_get) as get:
                YouTubeCollector().fetch_account()
                get.assert_called_once_with("channels", part="snippet,statistics,contentDetails", **expected)
