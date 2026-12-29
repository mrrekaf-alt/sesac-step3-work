import sqlite3

from app.db.idol_store import get_idol
from app.db.schedule_store import list_schedules


def get_idol_schedules(
    connection: sqlite3.Connection,
    idol_number: int,
    month: str | None = None,
) -> list[dict] | None:
    if get_idol(connection, idol_number) is None:
        return None
    return list_schedules(connection, idol_number, month)
