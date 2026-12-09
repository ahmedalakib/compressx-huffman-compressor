import sqlite3
from pathlib import Path


def get_connection(database_path: Path):
    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database_path)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(database_path: Path) -> None:
    with get_connection(database_path) as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS compression_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                original_filename TEXT,
                original_bytes INTEGER NOT NULL,
                original_symbols INTEGER NOT NULL,
                payload_bits INTEGER NOT NULL,
                container_bytes INTEGER NOT NULL,
                payload_ratio REAL,
                file_ratio REAL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                status TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS compression_files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                history_id INTEGER NOT NULL,
                storage_key TEXT NOT NULL UNIQUE,
                format_version INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(history_id) REFERENCES compression_history(id)
            );
            """
        )
