from sqlalchemy import create_engine, func
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .config import database_url
from .models import Base, Metric


def make_engine():
    engine = create_engine(database_url(), hide_parameters=True)
    Base.metadata.create_all(engine)
    return engine


def upsert(session: Session, model, row: dict) -> None:
    stmt = insert(model).values(**row)
    changes = {k: v for k, v in row.items() if k not in ("platform", "external_id")}
    changes["updated_at"] = func.now()
    session.execute(stmt.on_conflict_do_update(index_elements=["platform", "external_id"], set_=changes))


def snapshot(session: Session, platform: str, entity_type: str, external_id: str, values: dict) -> None:
    for name, value in values.items():
        if value is not None:  # hidden counters are skipped, not stored as 0
            session.add(Metric(platform=platform, entity_type=entity_type,
                               external_id=external_id, name=name, value=int(value)))
