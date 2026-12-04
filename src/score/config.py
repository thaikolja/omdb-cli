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

import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_REDIS_URL = "redis://localhost:6379/0"
DEFAULT_TIMEOUT = 8.0
DEFAULT_TTL = 86_400


class MissingApiKey(Exception):
    """OMDB_API_KEY is unset and --api-key was not passed."""

    def __init__(self) -> None:
        super().__init__(
            'OMDB_API_KEY is not set. Add export OMDB_API_KEY="…" to ~/.zshrc.'
        )


@dataclass(frozen=True, slots=True)
class Settings:
    api_key: str
    timeout: float
    redis_url: str
    cache_path: Path
    cache_enabled: bool
    refresh: bool
    cache_ttl: int


def require_api_key(override: str | None) -> str:
    key = (override or os.environ.get("OMDB_API_KEY") or "").strip()
    if not key:
        raise MissingApiKey()
    return key


def redis_url() -> str:
    value = os.environ.get("SCORE_REDIS_URL", DEFAULT_REDIS_URL).strip()
    return value or DEFAULT_REDIS_URL


def cache_path() -> Path:
    override = os.environ.get("SCORE_CACHE_PATH", "").strip()
    if override:
        return Path(override).expanduser()
    return Path.home() / ".cache" / "score" / "score.sqlite"


def load_settings(
    *,
    api_key: str | None,
    timeout: float,
    cache: bool,
    refresh: bool,
    cache_ttl: int,
) -> Settings:
    return Settings(
        api_key=require_api_key(api_key),
        timeout=timeout,
        redis_url=redis_url(),
        cache_path=cache_path(),
        cache_enabled=cache or refresh,
        refresh=refresh,
        cache_ttl=cache_ttl,
    )
