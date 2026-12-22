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

import httpx
import pytest

from score.omdb import AuthError, NetworkError, NotFound, OmdbClient, OmdbError
from tests.payloads import BAD_KEY, MATRIX, NOT_FOUND, SEARCH


def _client(handler: object) -> tuple[httpx.Client, OmdbClient]:
    http = httpx.Client(transport=httpx.MockTransport(handler))  # type: ignore[arg-type]
    return http, OmdbClient("secret-key", http, timeout=8)


def test_fetch_title_redacts_the_key() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["apikey"] == "secret-key"
        assert request.url.params["t"] == "The Matrix"
        assert request.url.params["y"] == "1999"
        assert request.headers["user-agent"].startswith("score/")
        return httpx.Response(200, json=MATRIX)

    http, client = _client(handler)
    with http:
        title = client.fetch_title(
            title="The Matrix",
            imdb_id=None,
            year=1999,
            kind="movie",
            season=None,
            episode=None,
            plot="short",
        )
    assert title.imdb_id == "tt0133093"
    assert "secret-key" not in client.last_url
    assert "apikey" not in client.last_url
    assert "t=The+Matrix" in client.last_url or "t=The%20Matrix" in client.last_url


def test_invalid_key_and_not_found() -> None:
    def missing(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=NOT_FOUND)

    http, client = _client(missing)
    with http, pytest.raises(NotFound):
        client.fetch_title(
            title="Nope",
            imdb_id=None,
            year=None,
            kind=None,
            season=None,
            episode=None,
            plot="short",
        )
    assert "secret-key" not in client.last_url

    def rejected(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=BAD_KEY)

    http, client = _client(rejected)
    with http, pytest.raises(AuthError, match="rejected"):
        client.fetch_title(
            title="Nope",
            imdb_id=None,
            year=None,
            kind=None,
            season=None,
            episode=None,
            plot="short",
        )


def test_search_returns_hits_and_empty_on_not_found() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.params["s"] == "matrix"
        return httpx.Response(200, json=SEARCH)

    http, client = _client(handler)
    with http:
        hits = client.search("matrix", year=1999, kind=None)
    assert [hit.imdb_id for hit in hits] == ["tt0133093", "tt0234215"]

    def missing(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=NOT_FOUND)

    http, client = _client(missing)
    with http:
        assert client.search("zzzz", year=None, kind=None) == []


def test_season_without_an_episode_is_not_a_score() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "Title": "The Office",
                "Season": "1",
                "Episodes": [{"Title": "Pilot", "imdbID": "tt0664521"}],
                "Response": "True",
            },
        )

    http, client = _client(handler)
    with http, pytest.raises(OmdbError, match="--episode"):
        client.fetch_title(
            title="The Office",
            imdb_id=None,
            year=None,
            kind="series",
            season=1,
            episode=None,
            plot="short",
        )


def test_timeout_does_not_keep_the_api_key() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=request)

    http, client = _client(handler)
    with http, pytest.raises(NetworkError, match="did not answer") as caught:
        client.fetch_title(
            title="The Matrix",
            imdb_id=None,
            year=None,
            kind=None,
            season=None,
            episode=None,
            plot="short",
        )
    assert caught.value.__cause__ is None
    assert "secret-key" not in str(caught.value)
    assert "secret-key" not in caught.value.detail
