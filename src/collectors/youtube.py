import os
import time
from datetime import datetime
from urllib.parse import unquote, urlsplit

import requests

from ..core.config import require
from .base import Collector

API = "https://www.googleapis.com/youtube/v3/"


def channel_identifier(value: str) -> str:
    if "://" not in value:
        return value
    url = urlsplit(value)
    if url.hostname in {"youtube.com", "www.youtube.com", "m.youtube.com"}:
        parts = url.path.strip("/").split("/")
        if parts[0] == "channel" and len(parts) >= 2 and parts[1].startswith("UC"):
            return parts[1]
        handle = unquote(parts[0])
        if handle.startswith("@"):
            return handle
    raise SystemExit("Use a YouTube /channel/UC... URL, UC channel ID or @handle")


class QuotaExceeded(Exception):
    pass


class YouTubeCollector(Collector):
    platform = "youtube"

    @classmethod
    def configured(cls):
        channels = [s.strip() for s in require("YOUTUBE_CHANNEL").split(",") if s.strip()]
        if not channels:
            raise SystemExit("Set at least one YouTube channel")
        for channel in dict.fromkeys(channels):
            yield cls(channel)

    def __init__(self, channel=None):
        self.http = requests.Session()
        # header, not URL parameter, so the key never appears in error messages or logs
        self.http.headers["X-goog-api-key"] = require("YOUTUBE_API_KEY")
        self.channel = channel_identifier(channel or require("YOUTUBE_CHANNEL"))
        self.max_videos = int(os.getenv("MAX_VIDEOS") or 5)
        if self.max_videos < 1:
            raise SystemExit("MAX_VIDEOS must be positive")
        self.uploads = self.account_id = None


    def _get(self, resource: str, **params) -> dict:
        for attempt in range(4):
            try:
                r = self.http.get(API + resource, params=params, timeout=30, allow_redirects=False)
            except (requests.Timeout, requests.ConnectionError):
                if attempt == 3:
                    raise RuntimeError(f"YouTube {resource}: connection failed") from None
                time.sleep(2 ** attempt)
                continue
            if r.status_code == 200:
                return r.json()
            error = r.json().get("error", {}) if "json" in r.headers.get("content-type", "") else {}
            reason = (error.get("errors") or [{}])[0].get("reason", "")
            if reason == "commentsDisabled":
                return {}
            if reason == "quotaExceeded":
                raise QuotaExceeded
            if r.status_code < 500 and r.status_code != 429:
                break
            if attempt < 3:
                time.sleep(2 ** attempt)
        raise RuntimeError(f"YouTube {resource}: HTTP {r.status_code} {reason}")


    def _pages(self, resource: str, **params):
        while True:
            data = self._get(resource, **params)
            yield from data.get("items", [])
            if not (token := data.get("nextPageToken")):
                return
            params["pageToken"] = token


    def fetch_account(self):
        key = "id" if self.channel.startswith("UC") else "forHandle"
        items = self._get("channels", part="snippet,statistics,contentDetails",
                          **{key: self.channel}).get("items")
        if not items:
            raise SystemExit(f"Channel not found: {self.channel}")
        c = items[0]
        self.account_id = c["id"]
        self.uploads = c["contentDetails"]["relatedPlaylists"]["uploads"]
        s = c["statistics"]
        row = {"platform": self.platform, "external_id": c["id"], "title": c["snippet"]["title"],
               "url": f"https://www.youtube.com/channel/{c['id']}"}
        return row, {"subscribers": s.get("subscriberCount"), "views": s.get("viewCount"),
                     "videos": s.get("videoCount")}


    def fetch_posts(self):
        ids = []
        for item in self._pages("playlistItems", part="contentDetails",
                                playlistId=self.uploads, maxResults=50):
            ids.append(item["contentDetails"]["videoId"])
            if len(ids) >= self.max_videos:
                break
        for i in range(0, len(ids), 50):
            data = self._get("videos", part="snippet,statistics", id=",".join(ids[i:i + 50]))
            for v in data.get("items", []):
                sn, st = v["snippet"], v.get("statistics", {})
                row = {"platform": self.platform, "external_id": v["id"], "account_id": self.account_id,
                       "title": sn["title"], "text": sn.get("description", ""),
                       "url": f"https://www.youtube.com/watch?v={v['id']}",
                       "published_at": datetime.fromisoformat(sn["publishedAt"])}
                yield row, {"views": st.get("viewCount"), "likes": st.get("likeCount"),
                            "comments": st.get("commentCount")}


    def _comment(self, c: dict, post_id: str, parent_id=None):
        sn = c["snippet"]
        row = {"platform": self.platform, "external_id": c["id"], "post_id": post_id,
               "parent_id": parent_id,
               "text": sn.get("textOriginal") or sn.get("textDisplay", ""),
               "published_at": datetime.fromisoformat(sn["publishedAt"])}
        return row, {"likes": sn.get("likeCount")}


    def fetch_comments(self, post_id):
        for thread in self._pages("commentThreads", part="snippet,replies", videoId=post_id,
                                  maxResults=100, textFormat="plainText"):
            top = thread["snippet"]["topLevelComment"]
            yield self._comment(top, post_id)
            replies = thread.get("replies", {}).get("comments", [])
            if thread["snippet"]["totalReplyCount"] > len(replies):
                replies = self._pages("comments", part="snippet", parentId=top["id"],
                                      maxResults=100, textFormat="plainText")
            for reply in replies:
                yield self._comment(reply, post_id, top["id"])
