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

from pathlib import Path

from score.cache import NullCache, make_key, open_cache
from score.cache.sqlite import SqliteCache


def test_make_key_ignores_dict_order() -> None:
    left = make_key("title", {"b": "1", "a": "2"})
    right = make_key("title", {"a": "2", "b": "1"})
    assert left == right


def test_sqlite_roundtrip_and_expiry(tmp_path: Path) -> None:
    clock = {"now": 1_000.0}
    cache = SqliteCache(tmp_path / "score.sqlite", now=lambda: clock["now"])
    cache.set("matrix", {"title": "The Matrix"}, ttl=10)
    assert cache.get("matrix") == {"title": "The Matrix"}
    cache.set("matrix", {"title": "Reloaded"}, ttl=10)
    assert cache.get("matrix") == {"title": "Reloaded"}
    clock["now"] = 1_010.0
    assert cache.get("matrix") is None
    cache.close()


def test_sqlite_files_are_private(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "score.sqlite"
    cache = SqliteCache(path)
    cache.close()
    assert path.stat().st_mode & 0o777 == 0o600
    assert path.parent.stat().st_mode & 0o777 == 0o700


def test_sqlite_ignores_corrupt_payload(tmp_path: Path) -> None:
    cache = SqliteCache(tmp_path / "score.sqlite", now=lambda: 50.0)
    cache._conn.execute(
        "INSERT INTO entries (key, payload, expires_at) VALUES ('bad', 'nope', 999)"
    )
    cache._conn.commit()
    assert cache.get("bad") is None
    cache.close()


def test_disabled_cache_does_not_create_a_database(tmp_path: Path) -> None:
    path = tmp_path / "score.sqlite"
    cache = open_cache(False, "redis://127.0.0.1:6399/0", path)
    assert isinstance(cache, NullCache)
    cache.set("k", {"a": 1}, 30)
    assert cache.get("k") is None
    assert not path.exists()


def test_open_cache_falls_back_to_sqlite(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "score.sqlite"
    cache = open_cache(True, "redis://127.0.0.1:6399/0", path)
    try:
        cache.set("k", {"a": 1}, 30)
        assert cache.get("k") == {"a": 1}
        assert cache.name in {"sqlite", "redis"}
    finally:
        cache.close()
