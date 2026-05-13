from collections.abc import Iterator
from typing import Any

from sqlalchemy import event
from sqlmodel import Session, SQLModel, create_engine

# Side-effect import: ensures all SQLModel tables are registered before metadata.create_all.
import app.models  # noqa: F401
from app.config import get_settings

_settings = get_settings()
engine = create_engine(
    _settings.database_url,
    echo=False,
    connect_args={"check_same_thread": False},
    pool_size=16,
    max_overflow=16,
)


@event.listens_for(engine, "connect")
def _set_sqlite_pragma(conn: Any, _connection_record: Any) -> None:
    cursor = conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA busy_timeout=5000")
    cursor.close()


def init_db() -> None:
    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    with Session(engine) as session:
        yield session
