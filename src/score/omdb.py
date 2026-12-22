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

from urllib.parse import urlencode

import httpx

from score import __version__
from score.models import SearchHit, Title, parse_search, parse_title

_ENDPOINT = "https://www.omdbapi.com/"


class OmdbError(Exception):
    def __init__(self, message: str, *, detail: str = "") -> None:
        super().__init__(message)
        self.detail = detail


class NotFound(OmdbError):
    pass


class AuthError(OmdbError):
    pass


class NetworkError(OmdbError):
    pass


class OmdbClient:
    def __init__(self, api_key: str, http: httpx.Client, *, timeout: float) -> None:
        self._api_key = api_key
        self._http = http
        self._timeout = timeout
        self.last_url = ""

    def fetch_title(
        self,
        *,
        title: str,
        imdb_id: str | None,
        year: int | None,
        kind: str | None,
        season: int | None,
        episode: int | None,
        plot: str,
    ) -> Title:
        params: dict[str, str] = {"plot": plot, "r": "json"}
        if imdb_id:
            params["i"] = imdb_id
        elif title:
            params["t"] = title
        if year is not None:
            params["y"] = str(year)
        if kind:
            params["type"] = kind
        if season is not None:
            params["Season"] = str(season)
        if episode is not None:
            params["Episode"] = str(episode)
        payload = self._get(params)
        # A season request without an episode returns a list, not one scored title.
        imdb_id = payload.get("imdbID")
        has_id = isinstance(imdb_id, str) and imdb_id.strip() not in {"", "N/A"}
        if isinstance(payload.get("Episodes"), list) and not has_id:
            raise OmdbError(
                "OMDb returned a season list. Pass --episode to score one episode.",
                detail=self.last_url,
            )
        try:
            return parse_title(payload)
        except ValueError as exc:
            raise OmdbError(str(exc), detail=self.last_url) from exc

    def search(
        self,
        query: str,
        *,
        year: int | None,
        kind: str | None,
    ) -> list[SearchHit]:
        params: dict[str, str] = {"s": query, "r": "json"}
        if year is not None:
            params["y"] = str(year)
        if kind:
            params["type"] = kind
        try:
            payload = self._get(params)
        except NotFound:
            return []
        return parse_search(payload)

    def _get(self, params: dict[str, str]) -> dict:
        full = {"apikey": self._api_key, **params}
        self.last_url = _redacted_url(full)
        try:
            # Drop the chained httpx error. Its request URL still contains the key.
            response = self._http.get(
                _ENDPOINT,
                params=full,
                timeout=self._timeout,
                headers={"User-Agent": f"score/{__version__}"},
                follow_redirects=False,
            )
        except httpx.TimeoutException:
            raise NetworkError(
                f"OMDb did not answer within {self._timeout:g}s.",
                detail=self.last_url,
            ) from None
        except httpx.HTTPError as exc:
            raise NetworkError(
                f"Could not reach OMDb ({type(exc).__name__}).",
                detail=self.last_url,
            ) from None
        if response.status_code != 200:
            raise NetworkError(
                f"OMDb returned HTTP {response.status_code}.",
                detail=self.last_url,
            )
        try:
            payload = response.json()
        except ValueError as exc:
            raise OmdbError(
                "OMDb returned a response that was not JSON.",
                detail=self.last_url,
            ) from exc
        if not isinstance(payload, dict):
            raise OmdbError(
                "OMDb returned an unexpected response.",
                detail=self.last_url,
            )
        if str(payload.get("Response")).lower() == "false":
            message = str(payload.get("Error") or "OMDb request failed.")
            lowered = message.lower()
            if "api key" in lowered:
                raise AuthError(
                    "OMDb rejected the API key. Check OMDB_API_KEY.",
                    detail=self.last_url,
                )
            if "not found" in lowered or "incorrect imdb" in lowered:
                raise NotFound(message, detail=self.last_url)
            raise OmdbError(message, detail=self.last_url)
        return payload


def _redacted_url(params: dict[str, str]) -> str:
    visible = [
        (key, value) for key, value in params.items() if key != "apikey" and value != ""
    ]
    return f"{_ENDPOINT}?{urlencode(visible)}"
