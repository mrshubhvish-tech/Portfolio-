import os
import sqlite3
from datetime import datetime, timezone


def init_db(database_path: str) -> None:
    directory = os.path.dirname(os.path.abspath(database_path))
    os.makedirs(directory, exist_ok=True)
    connection = sqlite3.connect(database_path, timeout=10)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS contact_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                message TEXT NOT NULL,
                submitted_at TEXT NOT NULL
            )
            """
        )
        connection.commit()
    finally:
        connection.close()


def save_contact_message(
    database_path: str, name: str, email: str, message: str
) -> None:
    connection = sqlite3.connect(database_path, timeout=10)
    try:
        connection.execute(
            """
            INSERT INTO contact_messages (name, email, message, submitted_at)
            VALUES (?, ?, ?, ?)
            """,
            (name, email, message, datetime.now(timezone.utc).isoformat()),
        )
        connection.commit()
    finally:
        connection.close()
