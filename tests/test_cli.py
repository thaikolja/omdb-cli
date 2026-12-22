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
import sys
from pathlib import Path

import httpx
import pytest

from score.cli import _cached, build_parser, main
from score.config import Settings
from score.models import parse_title
from tests.payloads import MATRIX, NOT_FOUND, SEARCH

FLAGS = (
    "--year",
    "--type",
    "--id",
    "--season",
    "--episode",
    "--search",
    "--director",
    "--plot",
    "--format",
    "--quiet",
    "--json",
    "--plain",
    "--no-color",
    "--open",
    "--timeout",
    "--api-key",
    "--cache",
    "--refresh",
    "--cache-ttl",
    "--verbose",
    "--version",
)


def test_help_lists_the_flags() -> None:
    text = build_parser().format_help()
    for flag in FLAGS:
        assert flag in text
    assert "compact (default)" in text


def test_usage_errors_exit_before_the_network() -> None:
    with pytest.raises(SystemExit) as missing:
        main([])
    assert missing.value.code == 2
    with pytest.raises(SystemExit) as episode:
        main(["Show", "--episode", "1"])
    assert episode.value.code == 2
    with pytest.raises(SystemExit) as imdb_id:
        main(["--id", "matrix"])
    assert imdb_id.value.code == 2
    with pytest.raises(SystemExit) as search_season:
        main(["Show", "--search", "--season", "1"])
    assert search_season.value.code == 2


def test_missing_api_key(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv("OMDB_API_KEY", raising=False)
    code = main(["The Matrix"])
    assert code == 1
    assert "OMDB_API_KEY" in capsys.readouterr().err


def test_compact_is_the_default(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("OMDB_API_KEY", "test-key")
    http, calls = _http(lambda request: httpx.Response(200, json=MATRIX))
    with http:
        code = main(["The", "Matrix"], http=http)
    assert code == 0
    out = capsys.readouterr().out
    assert "The Matrix (1999)" in out
    assert "[8.7]" in out
    assert "87%" in out
    assert "83%" not in out
    assert "Keanu" not in out
    assert "https://www.imdb.com/title/tt0133093/" in out
    assert "Poster" not in out
    assert calls["n"] == 1


def test_full_format_prints_the_extra_details(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("OMDB_API_KEY", "test-key")
    http, _calls = _http(lambda request: httpx.Response(200, json=MATRIX))
    with http:
        code = main(["The Matrix", "--format", "full", "--plain"], http=http)
    assert code == 0
    out = capsys.readouterr().out
    assert "Cast            Keanu Reeves" in out
    assert "Won 4 Oscars" in out
    assert "Box office      $172,076,928" in out


def test_positional_imdb_id(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("OMDB_API_KEY", "test-key")
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.url.params["i"])
        assert "t" not in request.url.params
        return httpx.Response(200, json=MATRIX)

    http, _calls = _http(handler)
    with http:
        assert main(["TT0133093", "--quiet"], http=http) == 0
        assert capsys.readouterr().out.strip() == "8.7  83%  73"
        assert (
            main(
                ["https://www.imdb.com/title/tt0133093/", "--quiet"],
                http=http,
            )
            == 0
        )
        assert (
            main(
                ["https://m.imdb.com/title/tt0133093?ref_=nv_sr", "--quiet"],
                http=http,
            )
            == 0
        )
    assert seen == ["tt0133093", "tt0133093", "tt0133093"]


def test_card_hides_the_raw_document(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("OMDB_API_KEY", "test-key")
    http, calls = _http(lambda request: httpx.Response(200, json=MATRIX))
    with http:
        code = main(["The", "Matrix", "--format", "card"], http=http)
    assert code == 0
    out = capsys.readouterr().out
    assert "The Matrix" in out
    assert "★★★★★★★★★☆" in out
    assert "83%" in out
    assert "Poster" not in out
    assert "imdbRating" not in out
    assert "example.test" not in out
    assert calls["n"] == 1


def test_director_flag_prints_the_names(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("OMDB_API_KEY", "test-key")
    http, _calls = _http(lambda request: httpx.Response(200, json=MATRIX))
    with http:
        code = main(["The Matrix", "--director", "--plain"], http=http)
    assert code == 0
    lines = capsys.readouterr().out.splitlines()
    assert "Director        Lana Wachowski, Lilly Wachowski" in lines


def test_quiet_json_and_search(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("OMDB_API_KEY", "test-key")

    def handler(request: httpx.Request) -> httpx.Response:
        if "s" in request.url.params:
            assert request.url.params["y"] == "1999"
            return httpx.Response(200, json=SEARCH)
        assert request.url.params["plot"] == "short"
        return httpx.Response(200, json=MATRIX)

    http, _calls = _http(handler)
    with http:
        assert main(["The Matrix", "--quiet"], http=http) == 0
        assert capsys.readouterr().out.strip() == "8.7  83%  73"
        assert main(["The Matrix", "--json"], http=http) == 0
        raw = capsys.readouterr().out
        payload = json.loads(raw)
        assert payload["scores"]["imdb"] == 8.7
        assert payload["actors"].startswith("Keanu")
        assert "Poster" not in raw
        assert "imdbRating" not in raw
        assert "Response" not in raw
        assert main(["matrix", "--search", "--year", "1999", "--plain"], http=http) == 0
        listed = capsys.readouterr().out
        assert "tt0133093" in listed
        assert "example.test" not in listed


def test_not_found_hides_the_key(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("OMDB_API_KEY", "test-key")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=NOT_FOUND)

    http, _calls = _http(handler)
    with http:
        code = main(["Nope", "--verbose"], http=http)
    err = capsys.readouterr().err
    assert code == 1
    assert 'OMDb has no match for "Nope".' in err
    assert "apikey" not in err.lower()
    assert "test-key" not in err
    assert "omdbapi.com" in err


def test_cache_and_refresh(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("OMDB_API_KEY", "test-key")
    monkeypatch.setenv("SCORE_CACHE_PATH", str(tmp_path / "score.sqlite"))
    monkeypatch.setenv("SCORE_REDIS_URL", "redis://127.0.0.1:6399/0")
    http, calls = _http(lambda request: httpx.Response(200, json=MATRIX))
    with http:
        assert main(["The Matrix", "--cache", "--plain"], http=http) == 0
        assert main(["The Matrix", "--cache", "--plain"], http=http) == 0
        assert calls["n"] == 1
        assert main(["The Matrix", "--refresh", "--plain"], http=http) == 0
        assert calls["n"] == 2
    assert "apikey" not in capsys.readouterr().out


def test_open_uses_the_imdb_page(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OMDB_API_KEY", "test-key")
    opened: list[str] = []
    monkeypatch.setattr("score.cli.webbrowser.open", lambda url: opened.append(url))
    http, _calls = _http(lambda request: httpx.Response(200, json=MATRIX))
    with http:
        assert main(["The Matrix", "--open", "--quiet"], http=http) == 0
    assert opened == ["https://www.imdb.com/title/tt0133093/"]


def test_api_key_flag_overrides_the_environment(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv("OMDB_API_KEY", raising=False)

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["apikey"] == "from-flag"
        return httpx.Response(200, json=MATRIX)

    http, _calls = _http(handler)
    with http:
        code = main(["The Matrix", "--api-key", "from-flag", "--quiet"], http=http)
    assert code == 0
    assert capsys.readouterr().out.strip() == "8.7  83%  73"


def test_no_color_disables_rich_output(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("OMDB_API_KEY", "test-key")
    monkeypatch.setenv("NO_COLOR", "")
    monkeypatch.setattr(sys.stdout, "isatty", lambda: True)
    http, _calls = _http(lambda request: httpx.Response(200, json=MATRIX))
    with http:
        assert main(["The Matrix"], http=http) == 0
    out = capsys.readouterr().out
    assert "[8.7]" in out
    assert "\x1b" not in out


def test_cache_read_failure_still_returns_the_score(tmp_path: Path) -> None:
    class Boom:
        name = "sqlite"

        def get(self, key: str) -> dict[str, object]:
            raise OSError("locked")

        def set(self, key: str, value: dict[str, object], ttl: int) -> None:
            raise OSError("locked")

        def close(self) -> None:
            return None

    settings = Settings(
        api_key="test-key",
        timeout=8,
        redis_url="redis://127.0.0.1:6399/0",
        cache_path=tmp_path / "score.sqlite",
        cache_enabled=True,
        refresh=False,
        cache_ttl=60,
    )
    title = parse_title(MATRIX)
    found = _cached(
        Boom(), settings, verbose=False, key="k", fetch=lambda: title, label="Fetching…"
    )
    assert found == title


def _http(handler: object) -> tuple[httpx.Client, dict[str, int]]:
    calls = {"n": 0}

    def wrapped(request: httpx.Request) -> httpx.Response:
        calls["n"] += 1
        return handler(request)  # type: ignore[operator]

    return httpx.Client(transport=httpx.MockTransport(wrapped)), calls
