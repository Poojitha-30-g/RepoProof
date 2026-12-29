"""
RepoProof SQLite report cache.

Stores repository analysis reports to reduce unnecessary
GitHub API requests.
"""

import json
import sqlite3

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path


class ReportCache:
    """Store and retrieve repository reports using SQLite."""

    def __init__(self, database_path="data/reports.db", ttl_hours=6):
        self.database_path = str(database_path)
        self.ttl_hours = max(0, float(ttl_hours))

        if self.database_path != ":memory:":
            Path(self.database_path).parent.mkdir(
                parents=True,
                exist_ok=True
            )

        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS reports (
                    repo_key TEXT PRIMARY KEY,
                    report_json TEXT NOT NULL,
                    saved_at TEXT NOT NULL
                )
            """)

    @contextmanager
    def _connect(self):
        """
        Open a database connection and always close it.

        The connection context handles transactions.
        The finally block ensures the connection is closed,
        even when a database operation raises an error.
        """
        connection = sqlite3.connect(
            self.database_path,
            timeout=10
        )

        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA busy_timeout = 10000")

        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @staticmethod
    def _parse_datetime(value):
        """Convert a stored timestamp into a timezone-aware datetime."""
        saved = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if saved.tzinfo is None:
            saved = saved.replace(tzinfo=timezone.utc)

        return saved

    def get(self, repo_key):
        """Return a cached report if it exists and has not expired."""
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT report_json, saved_at
                FROM reports
                WHERE repo_key = ?
                """,
                (repo_key,)
            ).fetchone()

        if not row:
            return None

        try:
            saved = self._parse_datetime(row["saved_at"])
            age = datetime.now(timezone.utc) - saved

            if age > timedelta(hours=self.ttl_hours):
                self.delete(repo_key)
                return None

            if age.total_seconds() < -300:
                self.delete(repo_key)
                return None

        except (ValueError, TypeError, OverflowError):
            self.delete(repo_key)
            return None

        try:
            return json.loads(row["report_json"])

        except (json.JSONDecodeError, TypeError):
            self.delete(repo_key)
            return None

    def set(self, repo_key, report):
        """Save or replace a repository analysis report."""
        payload = json.dumps(
            report,
            ensure_ascii=False
        )

        now = datetime.now(timezone.utc).isoformat()

        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO reports
                (repo_key, report_json, saved_at)
                VALUES (?, ?, ?)
                """,
                (repo_key, payload, now)
            )

    def delete(self, repo_key):
        """Delete one cached repository report."""
        with self._connect() as connection:
            connection.execute(
                "DELETE FROM reports WHERE repo_key = ?",
                (repo_key,)
            )

    def clear_expired(self):
        """Remove reports older than the configured cache lifetime."""
        cutoff = (
            datetime.now(timezone.utc)
            - timedelta(hours=self.ttl_hours)
        ).isoformat()

        with self._connect() as connection:
            cursor = connection.execute(
                "DELETE FROM reports WHERE saved_at < ?",
                (cutoff,)
            )

            return cursor.rowcount
