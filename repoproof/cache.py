
"""Small SQLite cache for individual public GitHub API responses."""

import json
import sqlite3
import time
from contextlib import closing
from pathlib import Path


class ReportCache:
    def __init__(self, database_path="data/reports.db", ttl_hours=6):
        self.database_path = str(database_path)
        self.default_ttl = max(1, int(ttl_hours * 3600))

        Path(self.database_path).parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with closing(self._connect()) as db:
            with db:
                db.execute("""
                    CREATE TABLE IF NOT EXISTS api_cache (
                        cache_key TEXT PRIMARY KEY,
                        payload TEXT NOT NULL,
                        saved_at REAL NOT NULL,
                        ttl_seconds INTEGER NOT NULL
                    )
                """)

                columns = {
                    row[1]
                    for row in db.execute(
                        "PRAGMA table_info(api_cache)"
                    )
                }

                if "ttl_seconds" not in columns:
                    db.execute("""
                        ALTER TABLE api_cache
                        ADD COLUMN ttl_seconds
                        INTEGER NOT NULL DEFAULT 21600
                    """)

    def _connect(self):
        db = sqlite3.connect(
            self.database_path,
            timeout=10
        )
        db.row_factory = sqlite3.Row
        return db

    def get(self, key, allow_expired=False):
        with closing(self._connect()) as db:
            row = db.execute(
                """
                SELECT payload, saved_at, ttl_seconds
                FROM api_cache
                WHERE cache_key = ?
                """,
                (key,)
            ).fetchone()

        if row is None:
            return None

        age = max(
            0,
            time.time() - row["saved_at"]
        )

        stale = age > row["ttl_seconds"]

        if stale and not allow_expired:
            return None

        return {
            "data": json.loads(row["payload"]),
            "age_seconds": int(age),
            "stale": stale
        }

    def set(self, key, value, ttl_seconds=None):
        ttl = int(
            ttl_seconds or self.default_ttl
        )

        with closing(self._connect()) as db:
            with db:
                db.execute(
                    """
                    INSERT INTO api_cache (
                        cache_key,
                        payload,
                        saved_at,
                        ttl_seconds
                    )
                    VALUES (?, ?, ?, ?)

                    ON CONFLICT(cache_key)
                    DO UPDATE SET
                        payload = excluded.payload,
                        saved_at = excluded.saved_at,
                        ttl_seconds = excluded.ttl_seconds
                    """,
                    (
                        key,
                        json.dumps(value),
                        time.time(),
                        ttl
                    )
                )

    def clear(self):
        with closing(self._connect()) as db:
            with db:
                db.execute(
                    "DELETE FROM api_cache"
                )
