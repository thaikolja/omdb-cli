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
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from textwrap import fill

from rich.console import Console, Group
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from score.models import SearchHit, Title

_CARD_WIDTH = 72


@dataclass(frozen=True, slots=True)
class View:
    format: str
    plot: str
    plain: bool
    color: bool
    quiet: bool
    as_json: bool


@dataclass(frozen=True, slots=True)
class ScoreRow:
    label: str
    value: str
    graphic: str
    note: str
    style: str


@contextmanager
def status(label: str) -> Iterator[None]:
    """Show a one-line spinner on a terminal. No pause when output is piped."""
    console = Console(stderr=True, highlight=False)
    if console.is_terminal:
        with console.status(label, spinner="dots"):
            yield
        return
    yield


def render_title(title: Title, view: View) -> None:
    if view.as_json:
        _write(json.dumps(title.to_dict(), indent=2, ensure_ascii=False))
        return
    if view.quiet:
        _write(quiet_line(title))
        return
    if view.format == "compact":
        _write(compact_line(title, plain=view.plain))
        return
    if view.plain or not view.color:
        _write(text_card(title, plot=view.plot, plain=view.plain))
        return
    console = Console(highlight=False)
    width = min(_CARD_WIDTH, console.width)
    console.print(rich_card(title, plot=view.plot, width=width))


def render_search(hits: list[SearchHit], view: View) -> None:
    if view.as_json:
        payload = [hit.to_dict() for hit in hits]
        _write(json.dumps(payload, indent=2, ensure_ascii=False))
        return
    if view.quiet or view.plain or not view.color:
        for hit in hits:
            _write(f"{hit.title}  {hit.year}  {hit.kind}  {hit.imdb_id}")
        return
    table = Table(box=None, show_header=True, header_style="dim", padding=(0, 2))
    table.add_column("Title")
    table.add_column("Year")
    table.add_column("Type")
    table.add_column("IMDb")
    for hit in hits:
        table.add_row(hit.title, hit.year, hit.kind, hit.imdb_id)
    Console(highlight=False).print(table)


def quiet_line(title: Title) -> str:
    scores = title.scores
    return (
        f"{format_imdb(scores.imdb)}  "
        f"{format_percent(scores.rotten_tomatoes)}  "
        f"{format_metascore(scores.metacritic)}"
    )


def compact_line(title: Title, *, plain: bool) -> str:
    rows = {row.label: row for row in score_rows(title, plain=plain)}
    imdb = rows["IMDb"]
    year = f" ({title.year})" if title.year else ""
    return (
        f"{title.title}{year}  "
        f"IMDb {imdb.value} {imdb.graphic}  "
        f"RT {rows['Rotten Tomatoes'].value}  "
        f"MC {rows['Metacritic'].value}"
    )


def text_card(title: Title, *, plot: str, plain: bool) -> str:
    head = "  ".join(
        bit for bit in (title.title, title.year, title.rated, title.runtime) if bit
    )
    lines = [head]
    sub = _subtitle(title)
    if sub:
        lines.append(sub)
    lines.append("")
    for row in score_rows(title, plain=plain):
        note = f"  {row.note}" if row.note else ""
        lines.append(f"{row.label:<16}{row.value:>5}  {row.graphic}{note}")
    shown = plot_text(title, plot)
    if shown:
        lines.extend(["", fill(shown, width=68)])
    if title.imdb_id:
        lines.extend(["", title.imdb_id])
    return "\n".join(lines)


def rich_card(title: Title, *, plot: str, width: int = _CARD_WIDTH) -> Panel:
    header = Text()
    header.append(title.title, style="bold")
    if title.year:
        header.append("  ")
        header.append(title.year)
    if title.rated:
        header.append("  ")
        header.append(title.rated, style="dim")
    if title.runtime:
        header.append("  ")
        header.append(title.runtime, style="dim")

    blocks: list[Text | Table] = [header]
    if title.genre or title.director:
        line = Text()
        if title.genre:
            line.append(title.genre, style="italic")
        if title.director:
            if title.genre:
                line.append("  ·  ", style="dim")
            line.append(title.director, style="dim")
        blocks.append(line)

    grid = Table.grid(padding=(0, 1))
    grid.add_column(width=16)
    grid.add_column(justify="right", width=5)
    grid.add_column(width=10, no_wrap=True)
    grid.add_column()
    for row in score_rows(title, plain=False):
        grid.add_row(
            Text(row.label, style="bold"),
            Text(row.value, style=row.style),
            Text(row.graphic, style=row.style),
            Text(row.note, style="dim"),
        )
    blocks.append(Text(""))
    blocks.append(grid)

    shown = plot_text(title, plot)
    if shown:
        blocks.append(Text(""))
        blocks.append(Text(shown))
    if title.imdb_id:
        blocks.append(Text(""))
        blocks.append(Text(title.imdb_id, style="dim"))

    return Panel(Group(*blocks), border_style="grey42", padding=(0, 1), width=width)


def score_rows(title: Title, *, plain: bool) -> list[ScoreRow]:
    scores = title.scores
    return [
        ScoreRow(
            "IMDb",
            format_imdb(scores.imdb),
            stars(scores.imdb, plain=plain),
            compact_votes(scores.imdb_votes),
            "yellow",
        ),
        ScoreRow(
            "Rotten Tomatoes",
            format_percent(scores.rotten_tomatoes),
            bar(scores.rotten_tomatoes, plain=plain),
            "",
            band(scores.rotten_tomatoes),
        ),
        ScoreRow(
            "Metacritic",
            format_metascore(scores.metacritic),
            bar(scores.metacritic, plain=plain),
            "",
            band(scores.metacritic),
        ),
    ]


def stars(score: float | None, *, plain: bool) -> str:
    on, off = ("*", ".") if plain else ("★", "☆")
    if score is None:
        return off * 10
    filled = max(0, min(10, round(score)))
    return on * filled + off * (10 - filled)


def bar(percent: int | None, *, plain: bool) -> str:
    on, off = ("#", "-") if plain else ("█", "░")
    if percent is None:
        return off * 10
    filled = max(0, min(10, round(percent / 10)))
    return on * filled + off * (10 - filled)


def format_imdb(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value:.1f}"


def format_percent(value: int | None) -> str:
    if value is None:
        return "n/a"
    return f"{value}%"


def format_metascore(value: int | None) -> str:
    if value is None:
        return "n/a"
    return str(value)


def compact_votes(raw: str) -> str:
    if not raw:
        return ""
    try:
        count = int(raw.replace(",", "").strip())
    except ValueError:
        return raw
    if count >= 1_000_000:
        text = f"{count / 1_000_000:.1f}M"
    elif count >= 10_000:
        text = f"{count / 1_000:.0f}K"
    elif count >= 1_000:
        text = f"{count / 1_000:.1f}K"
    else:
        text = str(count)
    return f"{text} votes"


def band(percent: int | None) -> str:
    if percent is None:
        return "dim"
    if percent >= 75:
        return "green"
    if percent >= 50:
        return "yellow"
    return "red"


def plot_text(title: Title, mode: str) -> str:
    if mode == "off" or not title.plot:
        return ""
    return title.plot


def _subtitle(title: Title) -> str:
    bits = [bit for bit in (title.genre, title.director) if bit]
    return "  ·  ".join(bits)


def _write(text: str) -> None:
    sys.stdout.write(text)
    if not text.endswith("\n"):
        sys.stdout.write("\n")
