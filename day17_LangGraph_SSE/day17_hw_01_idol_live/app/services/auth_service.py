import hashlib
import secrets
import sqlite3

from app.db import user_store
from app.db.database import connect_database


def _derive_password(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=2**14,
        r=8,
        p=1,
    )


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    password_hash = _derive_password(password, salt)
    return f"{salt.hex()}${password_hash.hex()}"


def verify_password(password: str, saved_hash: str) -> bool:
    try:
        salt_hex, expected_hex = saved_hash.split("$", maxsplit=1)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(expected_hex)
    except (ValueError, TypeError):
        return False
    actual = _derive_password(password, salt)
    return secrets.compare_digest(actual, expected)


def sign_up(
    connection: sqlite3.Connection,
    username: str,
    password: str,
    nickname: str,
) -> dict | None:
    if user_store.find_by_username(connection, username) is not None:
        return None
    password_hash = hash_password(password)
    with connection:
        member = user_store.add_member(connection, username, password_hash, nickname)
    if member is None:
        return None
    return {
        "member_id": member["member_id"],
        "username": member["username"],
        "nickname": member["nickname"],
        "role": member["role"],
    }


def login(
    connection: sqlite3.Connection,
    username: str,
    password: str,
) -> str | None:
    member = user_store.find_by_username(connection, username)
    if member is None or not verify_password(password, member["password_hash"]):
        return None

    access_token = secrets.token_urlsafe(32)
    with connection:
        user_store.delete_expired_sessions(connection)
        user_store.add_session(connection, access_token, member["member_id"])
    return access_token


def find_member_by_token(
    connection: sqlite3.Connection,
    access_token: str,
) -> dict | None:
    return user_store.find_by_token(connection, access_token)


def ensure_manager_account() -> None:
    connection = connect_database()
    try:
        if user_store.find_by_username(connection, "manager") is not None:
            return
        password_hash = hash_password("manager1234")
        with connection:
            user_store.add_member(
                connection,
                username="manager",
                password_hash=password_hash,
                nickname="매니저",
                role="manager",
            )
    finally:
        connection.close()
