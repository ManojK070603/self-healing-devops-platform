import json
import sqlite3
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path


class SQLiteHistoryStore:
    """Persist bounded monitoring history using SQLite."""

    def __init__(self, db_path, max_records=100):
        if max_records < 1:
            raise ValueError("max_records must be at least 1")

        self.db_path = str(db_path)
        self.max_records = max_records

        Path(self.db_path).parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        self._initialize_database()

    def _connect(self):
        return sqlite3.connect(
            self.db_path,
            timeout=10,
        )

    def _initialize_database(self):
        with self._connect() as connection:
            connection.execute("PRAGMA journal_mode=WAL")

            connection.execute("""
                CREATE TABLE IF NOT EXISTS monitoring_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    data_json TEXT NOT NULL
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_monitoring_history_service
                ON monitoring_history(service, id)
            """)

    def record(self, result):
        if not isinstance(result, dict):
            raise TypeError("result must be a dictionary")

        if not result.get("service"):
            raise ValueError("result must include a service name")

        entry = deepcopy(result)

        entry.setdefault(
            "timestamp",
            datetime.now(timezone.utc).isoformat(),
        )

        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO monitoring_history
                    (service, timestamp, data_json)
                VALUES (?, ?, ?)
                """,
                (
                    entry["service"],
                    entry["timestamp"],
                    json.dumps(entry),
                ),
            )

            connection.execute(
                """
                DELETE FROM monitoring_history
                WHERE service = ?
                AND id NOT IN (
                    SELECT id
                    FROM monitoring_history
                    WHERE service = ?
                    ORDER BY id DESC
                    LIMIT ?
                )
                """,
                (
                    entry["service"],
                    entry["service"],
                    self.max_records,
                ),
            )

        return deepcopy(entry)

    def get_history(self, service_name):
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT data_json
                FROM monitoring_history
                WHERE service = ?
                ORDER BY id ASC
                """,
                (service_name,),
            ).fetchall()

        return [json.loads(row[0]) for row in rows]

    def get_latest(self, service_name):
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT data_json
                FROM monitoring_history
                WHERE service = ?
                ORDER BY id DESC
                LIMIT 1
                """,
                (service_name,),
            ).fetchone()

        return json.loads(row[0]) if row else None

    def get_service_names(self):
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT DISTINCT service
                FROM monitoring_history
                ORDER BY service
                """
            ).fetchall()

        return [row[0] for row in rows]
