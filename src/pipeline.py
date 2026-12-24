import logging

from sqlalchemy.orm import Session

from .collectors.youtube import QuotaExceeded, YouTubeCollector
from .core.db import make_engine, snapshot, upsert
from .core.models import Account, Comment, Post

log = logging.getLogger("pipeline")
COLLECTORS = {"youtube": YouTubeCollector}  # add instagram etc. here


def run(platform: str) -> None:
    engine = make_engine()
    seen = set()
    failures = 0
    for collector in COLLECTORS[platform].configured():
        failures += collect(engine, collector, seen)
    if failures:
        raise SystemExit(1)


def collect(engine, collector, seen) -> int:
    platform = collector.platform
    posts = comments = failed = 0
    with Session(engine) as session:
        def save(model, entity_type, row, metrics):
            upsert(session, model, row)
            snapshot(session, platform, entity_type, row["external_id"], metrics)

        try:
            account, counters = collector.fetch_account()
            # An ID and a handle can refer to the same channel.
            if account["external_id"] in seen:
                log.info("Skipping duplicate account")
                return 0
            seen.add(account["external_id"])
            log.info("Processing account %d", len(seen))
            save(Account, "account", account, counters)
            session.commit()
            for row, metrics in collector.fetch_posts():
                save(Post, "post", row, metrics)
                session.commit()
                posts += 1
                try:
                    count = 0
                    for c_row, c_metrics in collector.fetch_comments(row["external_id"]):
                        save(Comment, "comment", c_row, c_metrics)
                        count += 1
                    session.commit()
                    comments += count
                except RuntimeError as e:  # one broken video must not stop the run
                    session.rollback()
                    failed += 1
                    log.warning("Skipped comments for one video: %s", e)
        except QuotaExceeded:
            session.rollback()
            log.error("Daily quota used up. Saved data is kept; run again after the reset.")
            raise SystemExit(2)
    log.info("done: %d posts, %d comments, %d comment fetches failed", posts, comments, failed)
    return failed
