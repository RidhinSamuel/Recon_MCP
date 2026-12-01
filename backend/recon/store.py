"""The check log: every consult and follow-up Recon handles, stored as JSON in SQLite."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path


class CheckStore:
    def __init__(self, path: Path | str):
        self.path = Path(path)
        if str(path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self._memory = sqlite3.connect(":memory:", check_same_thread=False) if str(path) == ":memory:" else None
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS checks (id TEXT PRIMARY KEY, created_at TEXT NOT NULL, record TEXT NOT NULL)")

    def _connect(self) -> sqlite3.Connection:
        return self._memory or sqlite3.connect(self.path)

    def save(self, record: dict) -> None:
        with self._connect() as db:
            db.execute("INSERT OR REPLACE INTO checks (id, created_at, record) VALUES (?, ?, ?)",
                       (record["id"], record["created_at"], json.dumps(record)))

    def get(self, check_id: str) -> dict | None:
        with self._connect() as db:
            row = db.execute("SELECT record FROM checks WHERE id = ?", (check_id,)).fetchone()
        return json.loads(row[0]) if row else None

    def list(self, limit: int = 100) -> list[dict]:
        with self._connect() as db:
            rows = db.execute("SELECT record FROM checks ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [json.loads(r[0]) for r in rows]
