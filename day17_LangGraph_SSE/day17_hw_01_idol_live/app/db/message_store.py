import sqlite3


def add_message(
    connection: sqlite3.Connection,
    member_id: int,
    idol_number: int,
    speaker: str,
    content: str,
    created_at: str,
    photo_url: str | None = None,
) -> None:
    connection.execute(
        """
        INSERT INTO messages (member_id, idol_number, speaker, content, photo_url, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (member_id, idol_number, speaker, content, photo_url, created_at),
    )


def list_recent_messages(
    connection: sqlite3.Connection,
    member_id: int,
    idol_number: int,
    limit: int = 10,
) -> list[dict]:
    rows = connection.execute(
        """
        SELECT speaker, content, photo_url, created_at FROM messages
        WHERE member_id = ? AND idol_number = ?
        ORDER BY message_id DESC LIMIT ?
        """,
        (member_id, idol_number, limit),
    ).fetchall()
    return [dict(row) for row in reversed(rows)]


def list_messages(
    connection: sqlite3.Connection,
    member_id: int,
    idol_number: int,
) -> list[dict]:
    rows = connection.execute(
        """
        SELECT speaker, content, photo_url, created_at FROM messages
        WHERE member_id = ? AND idol_number = ?
        ORDER BY message_id
        """,
        (member_id, idol_number),
    ).fetchall()
    return [dict(row) for row in rows]
