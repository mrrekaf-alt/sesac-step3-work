import sqlite3


def list_memories(
    connection: sqlite3.Connection,
    member_id: int,
    idol_number: int,
) -> list[dict]:
    rows = connection.execute(
        """
        SELECT memory_id, content, created_at
        FROM memories
        WHERE member_id = ? AND idol_number = ?
        ORDER BY created_at, memory_id
        """,
        (member_id, idol_number),
    ).fetchall()
    return [dict(row) for row in rows]


def delete_memory(
    connection: sqlite3.Connection,
    member_id: int,
    idol_number: int,
    memory_id: int,
) -> bool:
    cursor = connection.execute(
        """
        DELETE FROM memories
        WHERE member_id = ? AND idol_number = ? AND memory_id = ?
        """,
        (member_id, idol_number, memory_id),
    )
    return cursor.rowcount > 0


def add_memory(
    connection: sqlite3.Connection,
    member_id: int,
    idol_number: int,
    content: str,
    created_at: str,
) -> None:
    connection.execute(
        """
        INSERT INTO memories (member_id, idol_number, content, created_at)
        VALUES (?, ?, ?, ?)
        """,
        (member_id, idol_number, content, created_at),
    )
