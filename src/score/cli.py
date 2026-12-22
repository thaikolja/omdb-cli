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

import argparse
import os
import re
import sys
import webbrowser
from collections.abc import Sequence
from typing import Any

import httpx

from score import __version__
from score.cache import Cache, make_key, open_cache
from score.config import MissingApiKey, Settings, load_settings
from score.models import SearchHit, Title
from score.omdb import NotFound, OmdbClient, OmdbError
from score.render import View, render_search, render_title, status

_IMDB_ID = re.compile(r"tt\d+", re.IGNORECASE)
_IMDB_URL = re.compile(
    r"(?:https?://)?(?:[\w-]+\.)?imdb\.com/title/(tt\d+)(?:[/?#].*)?",
    re.IGNORECASE,
)


def main(argv: Sequence[str] | None = None, *, http: httpx.Client | None = None) -> int:
    _prepare_stdio()
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    validate(parser, args)
    try:
        settings = load_settings(
            api_key=args.api_key,
            timeout=args.timeout,
            cache=args.cache,
            refresh=args.refresh,
            cache_ttl=args.cache_ttl,
        )
    except MissingApiKey as exc:
        _fail(str(exc))
        return 1

    owns_http = http is None
    client_http = http if http is not None else httpx.Client(timeout=settings.timeout)
    client = OmdbClient(settings.api_key, client_http, timeout=settings.timeout)
    try:
        cache = open_cache(
            settings.cache_enabled,
            settings.redis_url,
            settings.cache_path,
        )
        try:
            return _execute(args, client, cache, settings)
        finally:
            cache.close()
    except KeyboardInterrupt:
        _fail("Stopped.")
        return 130
    except NotFound:
        target = args.imdb_id or args.query
        _fail(f'OMDb has no match for "{target}".')
        if args.verbose and client.last_url:
            _note(client.last_url)
        return 1
    except OmdbError as exc:
        _fail(str(exc))
        if args.verbose and exc.detail:
            _note(exc.detail)
        return 1
    finally:
        if owns_http:
            client_http.close()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="score",
        description="OMDb CLI looks up a movie or series by title or IMDb id.",
    )
    parser.add_argument(
        "title",
        nargs="*",
        help="Title words, or an IMDb id (tt0133093). Optional with --id.",
    )
    parser.add_argument(
        "-V",
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    lookup = parser.add_argument_group("lookup")
    lookup.add_argument(
        "-y",
        "--year",
        type=_year,
        help="Release year, to separate remakes.",
    )
    lookup.add_argument(
        "-t",
        "--type",
        choices=("movie", "series", "episode"),
        dest="kind",
        help="movie, series, or episode.",
    )
    lookup.add_argument(
        "-i",
        "--id",
        dest="imdb_id",
        metavar="IMDB_ID",
        help="IMDb id, such as tt0133093. Skips the title.",
    )
    lookup.add_argument("--season", type=_positive_int, help="Season number.")
    lookup.add_argument(
        "--episode",
        type=_positive_int,
        help="Episode number. Requires --season.",
    )
    lookup.add_argument(
        "-s",
        "--search",
        action="store_true",
        help="List matching titles instead of scoring one.",
    )

    output = parser.add_argument_group("output")
    output.add_argument(
        "-d",
        "--director",
        action="store_true",
        help="Show the director on its own line, with the scores.",
    )
    output.add_argument(
        "-p",
        "--plot",
        choices=("short", "full", "off"),
        default="short",
        help="Plot line. Default: short.",
    )
    output.add_argument(
        "-f",
        "--format",
        choices=("compact", "card", "full"),
        default="compact",
        help=(
            "compact (default): title, IMDb bar, and links. "
            "card: the main details. "
            "full: cast, awards, and box office too."
        ),
    )
    output.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="Print the three scores only. With --director, the director follows.",
    )
    output.add_argument(
        "--json",
        action="store_true",
        help="Print the parsed scores as JSON.",
    )
    output.add_argument("--plain", action="store_true", help="ASCII stars and bars.")
    output.add_argument("--no-color", action="store_true", help="Disable color.")
    output.add_argument(
        "--open",
        action="store_true",
        help="Open the IMDb page after a successful lookup.",
    )

    network = parser.add_argument_group("network")
    network.add_argument(
        "--timeout",
        type=_positive_float,
        default=8.0,
        help="HTTP timeout in seconds. Default: 8.",
    )
    network.add_argument("--api-key", help="Override OMDB_API_KEY for this run.")

    cache = parser.add_argument_group("cache")
    cache.add_argument(
        "--cache",
        action="store_true",
        help="Read and write a cache. Redis, then SQLite.",
    )
    cache.add_argument(
        "--refresh",
        action="store_true",
        help="Bypass the cache read and store a fresh response.",
    )
    cache.add_argument(
        "--cache-ttl",
        type=_positive_int,
        default=86_400,
        help="Cache lifetime in seconds. Default: 86400.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Print the request URL and cache status. The URL omits the API key.",
    )
    return parser


def validate(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    args.query = " ".join(args.title).strip()
    if args.episode is not None and args.season is None:
        parser.error("--episode requires --season")
    if args.search and args.imdb_id:
        parser.error("--search uses a title, not --id")
    if args.search and (args.season is not None or args.episode is not None):
        parser.error("--search does not take --season or --episode")
    if args.search and args.open:
        parser.error("--open needs a single title, not --search")
    if args.search and not args.query:
        parser.error("--search needs a title")
    if not args.search and not args.query and not args.imdb_id:
        parser.error("pass a title or --id")
    if args.imdb_id is not None:
        parsed = _as_imdb_id(args.imdb_id)
        if parsed is None:
            parser.error("--id must look like tt0133093")
        args.imdb_id = parsed
    elif not args.search:
        parsed = _as_imdb_id(args.query)
        if parsed is not None:
            args.imdb_id = parsed
            args.query = ""


def _execute(
    args: argparse.Namespace,
    client: OmdbClient,
    cache: Cache,
    settings: Settings,
) -> int:
    view = _view(args)
    if args.search:
        hits = _cached(
            cache,
            settings,
            args.verbose,
            _search_key(args),
            lambda: client.search(args.query, year=args.year, kind=args.kind),
            f"Searching {args.query}…",
        )
        if args.verbose and client.last_url:
            _note(client.last_url)
        if not hits:
            _fail(f'OMDb has no match for "{args.query}".')
            return 1
        render_search(hits, view)
        return 0

    title = _cached(
        cache,
        settings,
        args.verbose,
        _title_key(args),
        lambda: client.fetch_title(
            title=args.query,
            imdb_id=args.imdb_id,
            year=args.year,
            kind=args.kind,
            season=args.season,
            episode=args.episode,
            plot="full" if args.plot == "full" else "short",
        ),
        f"Fetching {args.query or args.imdb_id}…",
    )
    if not isinstance(title, Title):
        raise OmdbError("Cached title could not be read.")
    render_title(title, view)
    if args.open and title.imdb_id:
        webbrowser.open(f"https://www.imdb.com/title/{title.imdb_id}/")
    if args.verbose and client.last_url:
        _note(client.last_url)
    return 0


def _cached(
    cache: Cache,
    settings: Settings,
    verbose: bool,
    key: str,
    fetch: Any,
    label: str,
) -> Any:
    if settings.cache_enabled and not settings.refresh:
        try:
            hit = cache.get(key)
        except Exception as exc:
            # A broken cache must not block the live lookup.
            hit = None
            if verbose:
                _note(f"cache read failed ({type(exc).__name__})")
        if isinstance(hit, dict):
            parsed = _from_cache(hit)
            if parsed is not None:
                if verbose:
                    _note(f"cache hit ({cache.name})")
                return parsed
    with status(label):
        value = fetch()
    if settings.cache_enabled:
        # A cache that cannot be written must not hide the score we just fetched.
        try:
            cache.set(key, _to_cache(value), settings.cache_ttl)
        except Exception as exc:
            if verbose:
                _note(f"cache write failed ({type(exc).__name__})")
    return value


def _from_cache(hit: dict[str, Any]) -> Title | list[SearchHit] | None:
    if "results" in hit and "scores" not in hit:
        return _hits_from_cache(hit.get("results"))
    try:
        return Title.from_dict(hit)
    except (KeyError, TypeError, ValueError):
        return None


def _hits_from_cache(rows: object) -> list[SearchHit] | None:
    if not isinstance(rows, list):
        return None
    hits: list[SearchHit] = []
    for row in rows:
        if not isinstance(row, dict) or "title" not in row:
            return None
        hits.append(
            SearchHit(
                title=str(row["title"]),
                year=str(row.get("year") or ""),
                kind=str(row.get("type") or ""),
                imdb_id=str(row.get("imdb_id") or ""),
            )
        )
    return hits


def _to_cache(value: Any) -> dict[str, Any]:
    if isinstance(value, Title):
        return value.to_dict()
    if isinstance(value, list):
        return {"results": [hit.to_dict() for hit in value]}
    raise TypeError("nothing to cache")


def _search_key(args: argparse.Namespace) -> str:
    return make_key(
        "search",
        {
            "q": args.query,
            "year": _part(args.year),
            "type": _part(args.kind),
        },
    )


def _title_key(args: argparse.Namespace) -> str:
    return make_key(
        "title",
        {
            "title": "" if args.imdb_id else args.query,
            "id": _part(args.imdb_id),
            "year": _part(args.year),
            "type": _part(args.kind),
            "season": _part(args.season),
            "episode": _part(args.episode),
            "plot": "full" if args.plot == "full" else "short",
        },
    )


def _view(args: argparse.Namespace) -> View:
    machine = args.quiet or args.json
    plain = args.plain or machine
    color = sys.stdout.isatty() and not (plain or args.no_color or _no_color())
    return View(
        format=args.format,
        plot=args.plot,
        plain=plain,
        color=color,
        quiet=args.quiet,
        as_json=args.json,
        director=args.director,
    )


def _as_imdb_id(raw: str) -> str | None:
    text = raw.strip()
    if _IMDB_ID.fullmatch(text.rstrip("/")):
        return text.rstrip("/").lower()
    match = _IMDB_URL.fullmatch(text)
    if match:
        return match.group(1).lower()
    return None


def _part(value: object) -> str:
    if value is None:
        return ""
    return str(value)


def _no_color() -> bool:
    # https://no-color.org — an empty value still disables color.
    return "NO_COLOR" in os.environ


def _prepare_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(errors="replace")
        except (OSError, ValueError):
            continue


def _fail(message: str) -> None:
    sys.stderr.write(f"{message}\n")


def _note(message: str) -> None:
    sys.stderr.write(f"{message}\n")


def _year(raw: str) -> int:
    if not raw.isdigit() or len(raw) != 4:
        raise argparse.ArgumentTypeError("expected a four-digit year")
    year = int(raw)
    if year < 1888 or year > 2100:
        raise argparse.ArgumentTypeError("year is out of range")
    return year


def _positive_int(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected an integer") from exc
    if value <= 0:
        raise argparse.ArgumentTypeError("expected an integer greater than 0")
    return value


def _positive_float(raw: str) -> float:
    try:
        value = float(raw)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("expected a number") from exc
    if value <= 0:
        raise argparse.ArgumentTypeError("expected a number greater than 0")
    return value
