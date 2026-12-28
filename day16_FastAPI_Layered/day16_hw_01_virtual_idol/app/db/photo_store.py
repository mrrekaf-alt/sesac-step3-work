import sqlite3


def reserve_photo(
    connection: sqlite3.Connection,
    member_id: int,
    idol_number: int,
    korea_day: str,
    filename: str,
) -> int | None:
    with connection:
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            "DELETE FROM photo_requests WHERE status = 'pending' AND created_at < datetime('now', '-10 minutes')"
        )
        count = connection.execute(
            "SELECT COUNT(*) FROM photo_requests WHERE member_id = ? AND korea_day = ?",
            (member_id, korea_day),
        ).fetchone()[0]
        if count >= 3:
            return None
        cursor = connection.execute(
            """
            INSERT INTO photo_requests (member_id, idol_number, korea_day, filename, status)
            VALUES (?, ?, ?, ?, 'pending')
            """,
            (member_id, idol_number, korea_day, filename),
        )
        return cursor.lastrowid


def finish_photo(connection: sqlite3.Connection, photo_id: int) -> None:
    with connection:
        connection.execute(
            "UPDATE photo_requests SET status = 'ready' WHERE photo_id = ?",
            (photo_id,),
        )


def release_photo(connection: sqlite3.Connection, photo_id: int) -> None:
    with connection:
        connection.execute(
            "DELETE FROM photo_requests WHERE photo_id = ? AND status = 'pending'",
            (photo_id,),
        )
