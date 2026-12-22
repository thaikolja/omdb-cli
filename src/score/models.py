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

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True, slots=True)
class Scores:
    imdb: float | None
    imdb_votes: str
    rotten_tomatoes: int | None
    metacritic: int | None

    def to_dict(self) -> dict[str, Any]:
        return {
            "imdb": self.imdb,
            "imdb_votes": self.imdb_votes,
            "rotten_tomatoes": self.rotten_tomatoes,
            "metacritic": self.metacritic,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Scores:
        return cls(
            imdb=_maybe_float(data.get("imdb")),
            imdb_votes=str(data.get("imdb_votes") or ""),
            rotten_tomatoes=_maybe_int(data.get("rotten_tomatoes")),
            metacritic=_maybe_int(data.get("metacritic")),
        )


@dataclass(frozen=True, slots=True)
class Title:
    title: str
    year: str
    rated: str
    runtime: str
    genre: str
    director: str
    actors: str
    plot: str
    awards: str
    box_office: str
    imdb_id: str
    kind: str
    scores: Scores

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "year": self.year,
            "rated": self.rated,
            "runtime": self.runtime,
            "genre": self.genre,
            "director": self.director,
            "actors": self.actors,
            "plot": self.plot,
            "awards": self.awards,
            "box_office": self.box_office,
            "imdb_id": self.imdb_id,
            "type": self.kind,
            "scores": self.scores.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Title:
        scores = data.get("scores") or {}
        if not isinstance(scores, dict):
            raise TypeError("scores must be an object")
        return cls(
            title=str(data["title"]),
            year=str(data.get("year") or ""),
            rated=str(data.get("rated") or ""),
            runtime=str(data.get("runtime") or ""),
            genre=str(data.get("genre") or ""),
            director=str(data.get("director") or ""),
            actors=str(data.get("actors") or ""),
            plot=str(data.get("plot") or ""),
            awards=str(data.get("awards") or ""),
            box_office=str(data.get("box_office") or ""),
            imdb_id=str(data.get("imdb_id") or ""),
            kind=str(data.get("type") or ""),
            scores=Scores.from_dict(scores),
        )


@dataclass(frozen=True, slots=True)
class SearchHit:
    title: str
    year: str
    kind: str
    imdb_id: str

    def to_dict(self) -> dict[str, str]:
        return {
            "title": self.title,
            "year": self.year,
            "type": self.kind,
            "imdb_id": self.imdb_id,
        }


def parse_title(payload: dict[str, Any]) -> Title:
    name = _text(payload.get("Title"))
    if not name:
        raise ValueError("OMDb returned a title without a name")
    ratings = _rating_map(payload)
    metacritic = _percent(_text(payload.get("Metascore")))
    if metacritic is None:
        metacritic = _percent(ratings.get("Metacritic", ""))
    return Title(
        title=name,
        year=_text(payload.get("Year")),
        rated=_text(payload.get("Rated")),
        runtime=_text(payload.get("Runtime")),
        genre=_text(payload.get("Genre")),
        director=_text(payload.get("Director")),
        actors=_text(payload.get("Actors")),
        plot=_text(payload.get("Plot")),
        awards=_text(payload.get("Awards")),
        box_office=_text(payload.get("BoxOffice")),
        imdb_id=_text(payload.get("imdbID")),
        kind=_text(payload.get("Type")),
        scores=Scores(
            imdb=_float(_text(payload.get("imdbRating"))),
            imdb_votes=_text(payload.get("imdbVotes")),
            rotten_tomatoes=_percent(ratings.get("Rotten Tomatoes", "")),
            metacritic=metacritic,
        ),
    )


def parse_search(payload: dict[str, Any]) -> list[SearchHit]:
    rows = payload.get("Search") or []
    if not isinstance(rows, list):
        return []
    hits: list[SearchHit] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        hits.append(
            SearchHit(
                title=_text(row.get("Title")) or "Untitled",
                year=_text(row.get("Year")),
                kind=_text(row.get("Type")),
                imdb_id=_text(row.get("imdbID")),
            )
        )
    return hits


def _text(value: object) -> str:
    if not isinstance(value, str):
        return ""
    stripped = value.strip()
    if stripped.upper() == "N/A":
        return ""
    return stripped


def _float(value: str) -> float | None:
    if not value:
        return None
    try:
        return float(value)
    except ValueError:
        return None


def _percent(value: str) -> int | None:
    if not value:
        return None
    number = value.split("/", 1)[0].rstrip("%").replace(",", "").strip()
    try:
        return int(float(number))
    except ValueError:
        return None


def _rating_map(payload: dict[str, Any]) -> dict[str, str]:
    found: dict[str, str] = {}
    ratings = payload.get("Ratings")
    if not isinstance(ratings, list):
        return found
    for item in ratings:
        if not isinstance(item, dict):
            continue
        source = _text(item.get("Source"))
        rating = _text(item.get("Value"))
        if source and rating:
            found[source] = rating
    return found


def _maybe_float(value: object) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise TypeError("expected a number")
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        return _float(value)
    raise TypeError("expected a number")


def _maybe_int(value: object) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        raise TypeError("expected an integer")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        return _percent(value)
    raise TypeError("expected an integer")
