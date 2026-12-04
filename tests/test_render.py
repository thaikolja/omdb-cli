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

from io import StringIO

from rich.console import Console

from score.models import parse_title
from score.render import bar, compact_line, quiet_line, rich_card, stars, text_card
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


def test_plot_off_hides_the_plot() -> None:
    text = text_card(parse_title(MATRIX), plot="off", plain=True)
    assert "hacker" not in text
    assert "*********" in text


def test_quiet_and_compact_lines() -> None:
    title = parse_title(MATRIX)
    assert quiet_line(title) == "8.7  83%  73"
    compact = compact_line(title, plain=False)
    assert compact.startswith("The Matrix (1999)  IMDb 8.7 ★★★★★★★★★☆")
    assert "RT 83%" in compact
    assert "MC 73" in compact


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
