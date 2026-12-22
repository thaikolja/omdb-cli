# Look up movie and series scores from OMDb in the terminal.
#
# USAGE:  score "The Matrix" --year 1999
# OUTPUT: A short score card for IMDb, Rotten Tomatoes, and Metacritic.
#
# @author   Kolja Nolte
# @email    kolja.nolte@gmail.com
# @date     2026-12-04
# @license  MIT
# @version  0.1.0

import json
import os
import sqlite3
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any


class SqliteCache:
    name = "sqlite"

    def __init__(self, path: Path, *, now: Callable[[], float] | None = None) -> None:
        self._now = now or time.time
        parent = path.parent
        parent_existed = parent.exists()
        parent.mkdir(parents=True, exist_ok=True)
        if not parent_existed:
            _chmod(parent, 0o700)
        self._conn = sqlite3.connect(path, timeout=1)
        _chmod(path, 0o600)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS entries (
                key TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                expires_at INTEGER NOT NULL
            )
            """
        )
        self._conn.commit()

    def get(self, key: str) -> dict[str, Any] | None:
        self._purge()
        row = self._conn.execute(
            "SELECT payload FROM entries WHERE key = ? AND expires_at > ?",
            (key, int(self._now())),
        ).fetchone()
        self._conn.commit()
        if row is None:
            return None
        try:
            data = json.loads(row[0])
        except ValueError:
            return None
        if not isinstance(data, dict):
            return None
        return data

    def set(self, key: str, value: dict[str, Any], ttl: int) -> None:
        expires = int(self._now()) + ttl
        self._conn.execute(
            """
            INSERT INTO entries (key, payload, expires_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key) DO UPDATE SET
                payload = excluded.payload,
                expires_at = excluded.expires_at
            """,
            (key, json.dumps(value, sort_keys=True), expires),
        )
        self._purge()
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def _purge(self) -> None:
        self._conn.execute(
            "DELETE FROM entries WHERE expires_at <= ?",
            (int(self._now()),),
        )


def _chmod(path: Path, mode: int) -> None:
    try:
        os.chmod(path, mode)
    except OSError:
        return
