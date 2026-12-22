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
from typing import Any

import redis


class RedisCache:
    """Optional backend. Imported only when caching is turned on.

    `import redis` loads the third-party package, not this module.
    The short socket timeout keeps a down server from stalling the SQLite fallback.
    """

    name = "redis"

    def __init__(self, url: str) -> None:
        self._client = redis.Redis.from_url(
            url,
            socket_connect_timeout=0.4,
            socket_timeout=0.4,
        )
        try:
            self._client.ping()
        except Exception:
            self._client.close()
            raise

    def get(self, key: str) -> dict[str, Any] | None:
        raw = self._client.get(_namespaced(key))
        if raw is None:
            return None
        text = raw.decode("utf-8") if isinstance(raw, bytes) else str(raw)
        try:
            data = json.loads(text)
        except ValueError:
            return None
        if not isinstance(data, dict):
            return None
        return data

    def set(self, key: str, value: dict[str, Any], ttl: int) -> None:
        self._client.set(
            _namespaced(key),
            json.dumps(value, sort_keys=True),
            ex=ttl,
        )

    def close(self) -> None:
        self._client.close()


def _namespaced(key: str) -> str:
    return f"score:{key}"
