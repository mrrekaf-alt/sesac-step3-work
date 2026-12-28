from collections.abc import Iterator
import sqlite3

from app.db.database import connect_database


def get_database() -> Iterator[sqlite3.Connection]:
    connection = connect_database()
    try:
        yield connection
    finally:
        connection.close()
