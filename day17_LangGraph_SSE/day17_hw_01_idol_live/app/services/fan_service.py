import sqlite3

from app.db.idol_store import get_idol
from app.db.memory_store import delete_memory, list_memories


def get_memories(
    connection: sqlite3.Connection,
    member_id: int,
    idol_number: int,
) -> list[dict] | None:
    if get_idol(connection, idol_number) is None:
        return None
    return list_memories(connection, member_id, idol_number)


def remove_memory(
    connection: sqlite3.Connection,
    member_id: int,
    idol_number: int,
    memory_id: int,
) -> bool:
    if get_idol(connection, idol_number) is None:
        return False
    with connection:
        return delete_memory(connection, member_id, idol_number, memory_id)
