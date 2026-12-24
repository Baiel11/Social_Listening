from sqlalchemy import create_engine, func, or_
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .config import database_url
from .models import Metric


def make_engine():
    return create_engine(database_url(), hide_parameters=True)


def upsert(session: Session, model, row: dict) -> None:
    stmt = insert(model).values(**row)
    keys = list(model.__table__.primary_key.columns.keys())
    changes = {k: v for k, v in row.items() if k not in keys}
    changed = or_(*(model.__table__.c[k].is_distinct_from(stmt.excluded[k]) for k in changes))
    changes["updated_at"] = func.now()
    session.execute(stmt.on_conflict_do_update(index_elements=keys, set_=changes, where=changed))


def snapshot(session: Session, platform: str, entity_type: str, external_id: str, values: dict) -> None:
    for name, value in values.items():
        if value is not None:  # hidden counters are skipped, not stored as 0
            session.add(Metric(platform=platform, entity_type=entity_type,
                               external_id=external_id, name=name, value=int(value)))
