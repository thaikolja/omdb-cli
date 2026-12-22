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

from score.models import parse_search, parse_title
from tests.payloads import MATRIX, SEARCH


def test_parse_title_keeps_scores_and_drops_nothing_raw() -> None:
    title = parse_title(MATRIX)
    assert title.title == "The Matrix"
    assert title.year == "1999"
    assert title.imdb_id == "tt0133093"
    assert title.scores.imdb == 8.7
    assert title.scores.imdb_votes == "2,100,000"
    assert title.scores.rotten_tomatoes == 83
    assert title.scores.metacritic == 73
    assert title.awards.startswith("Won 4 Oscars")
    assert title.box_office == "$172,076,928"
    assert title.actors.startswith("Keanu")
    dumped = title.to_dict()
    assert "Poster" not in dumped
    assert "imdbRating" not in dumped
    assert "Response" not in dumped


def test_parse_title_treats_missing_scores_as_empty() -> None:
    payload = dict(MATRIX)
    payload["imdbRating"] = "N/A"
    payload["imdbVotes"] = "N/A"
    payload["Metascore"] = "N/A"
    payload["Ratings"] = []
    payload["Director"] = "N/A"
    title = parse_title(payload)
    assert title.scores.imdb is None
    assert title.scores.imdb_votes == ""
    assert title.scores.rotten_tomatoes is None
    assert title.scores.metacritic is None
    assert title.director == ""


def test_title_roundtrip() -> None:
    title = parse_title(MATRIX)
    again = type(title).from_dict(title.to_dict())
    assert again == title


def test_parse_search_ignores_posters() -> None:
    hits = parse_search(SEARCH)
    assert [hit.imdb_id for hit in hits] == ["tt0133093", "tt0234215"]
    assert hits[0].to_dict() == {
        "title": "The Matrix",
        "year": "1999",
        "type": "movie",
        "imdb_id": "tt0133093",
    }
