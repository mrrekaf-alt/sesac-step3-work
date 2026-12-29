import json
import sqlite3

from app.core.config import DATA_DIR, DATABASE_PATH


def connect_database() -> sqlite3.Connection:
    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=5.0,
        check_same_thread=False,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def initialize_database() -> None:
    with (DATA_DIR / "idols.json").open(encoding="utf-8") as file:
        idols = json.load(file)
    with (DATA_DIR / "schedules.json").open(encoding="utf-8") as file:
        schedules = json.load(file)

    connection = connect_database()
    try:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS idols (
                    idol_number INTEGER PRIMARY KEY,
                    name TEXT NOT NULL,
                    image TEXT NOT NULL,
                    age INTEGER NOT NULL,
                    personality TEXT NOT NULL,
                    speaking_style TEXT NOT NULL,
                    world TEXT NOT NULL,
                    look TEXT NOT NULL,
                    likes TEXT NOT NULL,
                    catchphrase TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS schedules (
                    schedule_number INTEGER PRIMARY KEY,
                    idol_number INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    starts_at TEXT NOT NULL,
                    UNIQUE (idol_number, starts_at),
                    FOREIGN KEY (idol_number) REFERENCES idols(idol_number)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS members (
                    member_id INTEGER PRIMARY KEY,
                    username TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    nickname TEXT NOT NULL,
                    role TEXT NOT NULL CHECK (role IN ('fan', 'manager'))
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    access_token TEXT PRIMARY KEY,
                    member_id INTEGER NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (member_id) REFERENCES members(member_id)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS memories (
                    memory_id INTEGER PRIMARY KEY,
                    member_id INTEGER NOT NULL,
                    idol_number INTEGER NOT NULL,
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (member_id) REFERENCES members(member_id),
                    FOREIGN KEY (idol_number) REFERENCES idols(idol_number)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    message_id INTEGER PRIMARY KEY,
                    member_id INTEGER NOT NULL,
                    idol_number INTEGER NOT NULL,
                    speaker TEXT NOT NULL CHECK (speaker IN ('fan', 'idol')),
                    content TEXT NOT NULL,
                    photo_url TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (member_id) REFERENCES members(member_id),
                    FOREIGN KEY (idol_number) REFERENCES idols(idol_number)
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS photo_requests (
                    photo_id INTEGER PRIMARY KEY,
                    member_id INTEGER NOT NULL,
                    idol_number INTEGER NOT NULL,
                    korea_day TEXT NOT NULL,
                    filename TEXT NOT NULL UNIQUE,
                    status TEXT NOT NULL CHECK (status IN ('pending', 'ready')),
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (member_id) REFERENCES members(member_id),
                    FOREIGN KEY (idol_number) REFERENCES idols(idol_number)
                )
                """
            )
            connection.executemany(
                """
                INSERT OR IGNORE INTO idols (
                    idol_number, name, image, age, personality, speaking_style,
                    world, look, likes, catchphrase
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        idol["idol_number"],
                        idol["name"],
                        idol["image"],
                        idol["age"],
                        idol["personality"],
                        idol["speaking_style"],
                        idol["world"],
                        idol["look"],
                        json.dumps(idol["likes"], ensure_ascii=False),
                        idol["catchphrase"],
                    )
                    for idol in idols
                ],
            )
            connection.executemany(
                """
                INSERT OR IGNORE INTO schedules (
                    schedule_number, idol_number, title, kind, starts_at
                ) VALUES (?, ?, ?, ?, ?)
                """,
                [
                    (
                        schedule["schedule_number"],
                        schedule["idol_number"],
                        schedule["title"],
                        schedule["kind"],
                        schedule["starts_at"],
                    )
                    for schedule in schedules
                ],
            )
    finally:
        connection.close()
