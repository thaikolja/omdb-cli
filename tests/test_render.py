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

import re
from io import StringIO

from rich.console import Console

from score.models import parse_title
from score.render import (
    bar,
    compact_text,
    quiet_line,
    rich_card,
    rich_compact,
    stars,
    text_card,
    text_full,
)
from tests.payloads import MATRIX


def test_stars_and_bars_round_to_the_sample() -> None:
    assert stars(8.7, plain=False) == "★★★★★★★★★☆"
    assert stars(8.7, plain=True) == "*********."
    assert stars(None, plain=False) == "☆" * 10
    assert bar(83, plain=False) == "████████░░"
    assert bar(73, plain=True) == "#######---"
    assert bar(None, plain=True) == "-" * 10


def test_text_card_is_a_score_card_not_the_payload() -> None:
    title = parse_title(MATRIX)
    text = text_card(title, plot="short", plain=False)
    assert "The Matrix  1999  R  136 min" in text
    assert "Action, Sci-Fi  ·  Lana Wachowski, Lilly Wachowski" in text
    assert "★★★★★★★★★☆" in text
    assert "2.1M votes" in text
    assert "83%" in text
    assert "tt0133093" in text
    assert "hacker" in text
    assert "Poster" not in text
    assert "example.test" not in text
    assert "Keanu" not in text
    assert "imdbRating" not in text


def test_director_flag_adds_a_fixed_row() -> None:
    title = parse_title(MATRIX)
    text = text_card(title, plot="short", plain=False, director=True)
    assert "Director        Lana Wachowski, Lilly Wachowski" in text
    assert "Action, Sci-Fi  ·  Lana" not in text


def test_plot_off_hides_the_plot() -> None:
    text = text_card(parse_title(MATRIX), plot="off", plain=True)
    assert "hacker" not in text
    assert "*********" in text


def test_quiet_and_compact_lines() -> None:
    title = parse_title(MATRIX)
    assert quiet_line(title) == "8.7  83%  73"
    compact = compact_text(title, plain=False)
    assert compact.startswith("The Matrix (1999)\n")
    assert "[8.7]" in compact
    assert "87%" in compact
    assert "█" * 17 + "░" * 3 in compact
    assert "83%" not in compact
    assert "hacker" not in compact
    assert "Keanu" not in compact
    lines = compact.splitlines()
    assert lines[4] == "IMDb    https://www.imdb.com/title/tt0133093/"
    assert lines[5] == "Ratings https://www.imdb.com/title/tt0133093/ratings/"
    assert lines[6] == "Reviews https://www.imdb.com/title/tt0133093/reviews/"


def test_compact_without_a_score_or_id() -> None:
    payload = dict(MATRIX)
    payload["imdbRating"] = "N/A"
    payload["imdbID"] = "N/A"
    payload["Year"] = "N/A"
    text = compact_text(parse_title(payload), plain=True)
    assert text.startswith("The Matrix\n")
    assert "[n/a]" in text
    assert "n/a" in text.splitlines()[2]
    assert "https://" not in text


def test_full_text_adds_cast_awards_and_box_office() -> None:
    text = text_full(parse_title(MATRIX), plot="short", plain=True)
    assert "The Matrix (1999)" in text
    assert "movie" in text
    assert "Cast            Keanu Reeves" in text
    assert "Won 4 Oscars" in text
    assert "Box office      $172,076,928" in text
    assert "83%" in text
    assert "https://www.imdb.com/title/tt0133093/reviews/" in text


def test_rich_compact_links_the_labels() -> None:
    buffer = StringIO()
    console = Console(
        file=buffer,
        force_terminal=True,
        width=80,
        color_system="truecolor",
        highlight=False,
    )
    console.print(rich_compact(parse_title(MATRIX), director=False))
    text = buffer.getvalue()
    assert "The Matrix (1999)" in text
    assert "8.7" in text
    assert "87%" in text
    assert "█" in text
    assert "IMDb" in text
    assert "Ratings" in text
    assert "Reviews" in text
    assert re.search(
        r"\x1b\]8;[^\x1b]*https://www.imdb.com/title/tt0133093/",
        text,
    )
    visible = re.sub(r"\x1b\[[0-9;]*m", "", text)
    visible = re.sub(r"\x1b\]8;[^\x1b]*\x1b\\", "", visible)
    assert "https://" not in visible
    assert "83%" not in text
    assert "Rotten" not in text


def test_rich_card_prints_stars() -> None:
    buffer = StringIO()
    console = Console(
        file=buffer,
        force_terminal=True,
        width=80,
        color_system="standard",
        highlight=False,
    )
    console.print(rich_card(parse_title(MATRIX), plot="short", width=72))
    text = buffer.getvalue()
    assert "The Matrix" in text
    assert "★" in text
    assert "Poster" not in text
    assert "example.test" not in text
