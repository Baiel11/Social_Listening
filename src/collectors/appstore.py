"""Public Apple catalog metadata only. Never follow a user-supplied URL."""
import logging
import os
import re
import time
from decimal import Decimal
from urllib.parse import urlsplit

import requests

from ..core.config import require

LOOKUP = "https://itunes.apple.com/lookup"
log = logging.getLogger(__name__)


def app_id(value: str) -> int:
    value = value.strip()
    if "://" in value:
        url = urlsplit(value)
        if url.hostname != "apps.apple.com" or "/app/" not in url.path:
            raise ValueError("Expected an apps.apple.com link")
        value = url.path.rstrip("/").split("/")[-1]
    if not re.fullmatch(r"(?:id)?[1-9][0-9]{0,17}", value):
        raise ValueError("Expected a numeric Apple ID or an App Store link ending in /id123")
    return int(value.removeprefix("id"))


def parse_item(item, expected_id, country):
    if item["trackId"] != expected_id or item["wrapperType"] != "software":
        raise ValueError("Unexpected lookup result")
    fields = ("trackName", "sellerName", "bundleId", "trackViewUrl", "version")
    if not all(isinstance(item.get(k), str) and item[k].strip() for k in fields):
        raise ValueError("Missing application metadata")
    row = dict(app_id=expected_id, storefront=country, name=item["trackName"],
               publisher=item["sellerName"], bundle_id=item["bundleId"], url=item["trackViewUrl"])
    observation = dict(app_id=expected_id, storefront=country, version=item["version"])
    for suffix, prefix in (("", ""), ("ForCurrentVersion", "version_")):
        rating = item.get("averageUserRating" + suffix)
        count = item.get("userRatingCount" + suffix)
        if rating is not None and (not isinstance(rating, (int, float, Decimal)) or not 0 <= rating <= 5):
            raise ValueError("Invalid rating")
        if count is not None and (type(count) is not int or count < 0):
            raise ValueError("Invalid rating count")
        observation[prefix + "rating"] = rating
        observation[prefix + "rating_count"] = count
    return row, observation


def lookup(http, identifier, country):
    response = http.get(LOOKUP, params={"id": identifier, "country": country},
                        timeout=(5, 20), allow_redirects=False)
    if response.status_code != 200:
        raise RuntimeError(f"Apple HTTP {response.status_code}")
    results = response.json(parse_float=Decimal)["results"]
    if len(results) != 1:
        raise ValueError("No unique result for storefront")
    return parse_item(results[0], identifier, country)


def collect(save):
    country = os.getenv("APPSTORE_COUNTRY", "kg").strip().lower()
    if not re.fullmatch("[a-z]{2}", country):
        raise ValueError("APPSTORE_COUNTRY must be a two-letter code")
    ids = set()
    failed = 0
    with requests.Session() as http:
        for index, value in enumerate(require("APPSTORE_IDS").split(","), 1):
            try:
                identifier = app_id(value)
                if identifier in ids:
                    continue
                if ids:
                    time.sleep(3.2)
                ids.add(identifier)
                pair = lookup(http, identifier, country)
            except (requests.ConnectionError, requests.Timeout, ValueError, KeyError, TypeError) as exc:
                failed += 1
                log.warning("App #%d unavailable or invalid (%s)", index, type(exc).__name__)
                continue
            save(*pair)
    log.info("App Store: %d distinct IDs requested, %d failures", len(ids), failed)
    return failed
