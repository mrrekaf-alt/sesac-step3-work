import sqlite3

from app.db.idol_store import get_idol, list_idols


def get_idol_list(connection: sqlite3.Connection) -> list[dict]:
    return list_idols(connection)


def get_idol_profile(
    connection: sqlite3.Connection,
    idol_number: int,
) -> dict | None:
    return get_idol(connection, idol_number)
