import sqlite3

from app.db.idol_store import get_idol
from app.db.schedule_store import add_schedule


class ScheduleConflictError(Exception):
    pass


def create_schedule(
    connection: sqlite3.Connection,
    idol_number: int,
    title: str,
    kind: str,
    starts_at: str,
) -> dict | None:
    if get_idol(connection, idol_number) is None:
        return None
    try:
        with connection:
            return add_schedule(connection, idol_number, title, kind, starts_at)
    except sqlite3.IntegrityError as error:
        raise ScheduleConflictError from error
