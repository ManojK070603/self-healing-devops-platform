import sqlite3
from datetime import datetime, timezone
from pathlib import Path


class SQLiteIncidentManager:
    """Persist monitoring incidents using SQLite."""

    def __init__(self, db_path):
        self.db_path = str(db_path)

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
                CREATE TABLE IF NOT EXISTS incidents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    service TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    resolved_at TEXT
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_incidents_status
                ON incidents(status)
            """)

    def create_incident(self, service, reason):
        created_at = datetime.now(timezone.utc).isoformat()

        with self._connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO incidents (
                    service, reason, status, created_at
                )
                VALUES (?, ?, 'open', ?)
                """,
                (service, reason, created_at),
            )

            incident_id = cursor.lastrowid

        return {
            "id": incident_id,
            "service": service,
            "reason": reason,
            "status": "open",
            "created_at": created_at,
        }

    def resolve_incident(self, incident_id):
        resolved_at = datetime.now(timezone.utc).isoformat()

        with self._connect() as connection:
            connection.execute(
                """
                UPDATE incidents
                SET status = 'resolved',
                    resolved_at = ?
                WHERE id = ? AND status = 'open'
                """,
                (resolved_at, incident_id),
            )

            row = connection.execute(
                """
                SELECT id, service, reason, status,
                       created_at, resolved_at
                FROM incidents
                WHERE id = ?
                """,
                (incident_id,),
            ).fetchone()

        return self._row_to_dict(row) if row else None

    def list_incidents(self):
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, service, reason, status,
                       created_at, resolved_at
                FROM incidents
                ORDER BY id ASC
                """
            ).fetchall()

        return [self._row_to_dict(row) for row in rows]

    @staticmethod
    def _row_to_dict(row):
        return {
            "id": row[0],
            "service": row[1],
            "reason": row[2],
            "status": row[3],
            "created_at": row[4],
            "resolved_at": row[5],
        }
