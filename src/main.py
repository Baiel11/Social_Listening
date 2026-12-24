import argparse
import logging

from alembic import command
from alembic.config import Config
from sqlalchemy import func, insert, update

from .core.db import make_engine
from .core.models import JobRun
from .pipeline import COLLECTORS, run


def migrate(engine):
    config = Config("alembic.ini")
    with engine.begin() as conn:
        config.attributes["connection"] = conn
        command.upgrade(config, "head")


def execute(platform, engine):
    migrate(engine)
    with engine.begin() as conn:
        job_id = conn.scalar(insert(JobRun).values(platform=platform).returning(JobRun.id))
    code = 1
    try:
        run(platform, engine)
        code = 0
    except SystemExit as exc:
        if isinstance(exc.code, int):
            code = exc.code
        else:
            logging.error("%s", exc.code)
    except Exception as exc:
        logging.error("%s failed (%s)", platform, type(exc).__name__)
        if isinstance(exc, RuntimeError):
            logging.error("%s", exc)
    finally:
        with engine.begin() as conn:
            conn.execute(update(JobRun).where(JobRun.id == job_id)
                         .values(finished_at=func.now(), exit_code=code))
    return code


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description="O! social listening collector")
    parser.add_argument("--platform", choices=COLLECTORS, default="youtube")
    raise SystemExit(execute(parser.parse_args().platform, make_engine()))
