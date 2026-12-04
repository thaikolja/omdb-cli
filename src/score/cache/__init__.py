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
from pathlib import Path
from typing import Any, Protocol

from score.cache.sqlite import SqliteCache


class Cache(Protocol):
    name: str

    def get(self, key: str) -> dict[str, Any] | None: ...

    def set(self, key: str, value: dict[str, Any], ttl: int) -> None: ...

    def close(self) -> None: ...


class NullCache:
    """Used when caching is off, or when both backends are unavailable."""

    name = "off"

    def get(self, key: str) -> None:
        return None

    def set(self, key: str, value: dict[str, Any], ttl: int) -> None:
        return None

    def close(self) -> None:
        return None


def make_key(namespace: str, parts: dict[str, str]) -> str:
    body = json.dumps(parts, sort_keys=True, separators=(",", ":"))
    return f"{namespace}:{body}"


def open_cache(enabled: bool, redis_url: str, sqlite_path: Path) -> Cache:
    """Redis first, SQLite if Redis is missing or unreachable, else nothing.

    A failed backend must not stop a live lookup. The broad catch is the
    fallback itself: import errors, refused connections, and unwritable paths.
    """
    if not enabled:
        return NullCache()
    try:
        from score.cache.redis import RedisCache

        return RedisCache(redis_url)
    except Exception:
        pass
    try:
        return SqliteCache(sqlite_path)
    except Exception:
        return NullCache()
