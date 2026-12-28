import sqlite3


def find_by_username(connection: sqlite3.Connection, username: str) -> dict | None:
    row = connection.execute(
        "SELECT * FROM members WHERE username = ?",
        (username,),
    ).fetchone()
    return dict(row) if row is not None else None


def add_member(
    connection: sqlite3.Connection,
    username: str,
    password_hash: str,
    nickname: str,
    role: str = "fan",
) -> dict | None:
    cursor = connection.execute(
        """
        INSERT INTO members (username, password_hash, nickname, role)
        VALUES (?, ?, ?, ?)
        ON CONFLICT (username) DO NOTHING
        """,
        (username, password_hash, nickname, role),
    )
    if cursor.rowcount == 0:
        return None
    row = connection.execute(
        "SELECT * FROM members WHERE member_id = ?",
        (cursor.lastrowid,),
    ).fetchone()
    return dict(row)


def add_session(connection: sqlite3.Connection, access_token: str, member_id: int) -> None:
    connection.execute(
        "INSERT INTO sessions (access_token, member_id) VALUES (?, ?)",
        (access_token, member_id),
    )


def find_by_token(connection: sqlite3.Connection, access_token: str) -> dict | None:
    row = connection.execute(
        """
        SELECT members.member_id, members.username, members.nickname, members.role
        FROM sessions
        JOIN members ON members.member_id = sessions.member_id
        WHERE sessions.access_token = ?
          AND sessions.created_at > datetime('now', '-1 hour')
        """,
        (access_token,),
    ).fetchone()
    return dict(row) if row is not None else None


def delete_expired_sessions(connection: sqlite3.Connection) -> None:
    connection.execute(
        "DELETE FROM sessions WHERE created_at <= datetime('now', '-1 hour')"
    )
