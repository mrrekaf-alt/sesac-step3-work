import sqlite3


def _next_month(month: str) -> str:
    year, month_number = (int(part) for part in month.split("-"))
    if month_number == 12:
        return f"{year + 1:04d}-01-01T00:00"
    return f"{year:04d}-{month_number + 1:02d}-01T00:00"


def list_schedules(
    connection: sqlite3.Connection,
    idol_number: int,
    month: str | None = None,
) -> list[dict]:
    if month is None:
        rows = connection.execute(
            """
            SELECT schedule_number, title, kind, starts_at
            FROM schedules
            WHERE idol_number = ?
            ORDER BY starts_at
            """,
            (idol_number,),
        ).fetchall()
    else:
        start = f"{month}-01T00:00"
        end = _next_month(month)
        rows = connection.execute(
            """
            SELECT schedule_number, title, kind, starts_at
            FROM schedules
            WHERE idol_number = ? AND starts_at >= ? AND starts_at < ?
            ORDER BY starts_at
            """,
            (idol_number, start, end),
        ).fetchall()
    return [dict(row) for row in rows]


def add_schedule(
    connection: sqlite3.Connection,
    idol_number: int,
    title: str,
    kind: str,
    starts_at: str,
) -> dict:
    cursor = connection.execute(
        """
        INSERT INTO schedules (idol_number, title, kind, starts_at)
        VALUES (?, ?, ?, ?)
        """,
        (idol_number, title, kind, starts_at),
    )
    row = connection.execute(
        """
        SELECT schedule_number, idol_number, title, kind, starts_at
        FROM schedules WHERE schedule_number = ?
        """,
        (cursor.lastrowid,),
    ).fetchone()
    return dict(row)


def find_upcoming_schedules(
    connection: sqlite3.Connection,
    idol_number: int,
    now_korea: str,
    kind: str | None = None,
) -> list[dict]:
    if kind:
        rows = connection.execute(
            """
            SELECT schedule_number, title, kind, starts_at FROM schedules
            WHERE idol_number = ? AND starts_at >= ? AND kind = ?
            ORDER BY starts_at LIMIT 10
            """,
            (idol_number, now_korea, kind),
        ).fetchall()
    else:
        rows = connection.execute(
            """
            SELECT schedule_number, title, kind, starts_at FROM schedules
            WHERE idol_number = ? AND starts_at >= ?
            ORDER BY starts_at LIMIT 10
            """,
            (idol_number, now_korea),
        ).fetchall()
    return [dict(row) for row in rows]
