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
from rich.style import Style
from rich.table import Table
from rich.text import Text

from score.models import SearchHit, Title

_CARD_WIDTH = 72
_BAR_WIDTH = 20


@dataclass(frozen=True, slots=True)
class View:
    format: str
    plot: str
    plain: bool
    color: bool
    quiet: bool
    as_json: bool
    director: bool = False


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
        text = quiet_line(title)
        if view.director:
            text += "\n" + director_row(title)
        _write(text)
        return
    if view.format == "compact":
        if view.plain or not view.color:
            _write(compact_text(title, plain=view.plain, director=view.director))
            return
        console = Console(highlight=False)
        console.print(rich_compact(title, director=view.director))
        return
    full = view.format == "full"
    if view.plain or not view.color:
        renderer = text_full if full else text_card
        _write(
            renderer(
                title,
                plot=view.plot,
                plain=view.plain,
                director=view.director,
            )
        )
        return
    console = Console(highlight=False)
    width = min(_CARD_WIDTH, console.width)
    console.print(
        rich_card(
            title,
            plot=view.plot,
            width=width,
            director=view.director,
            full=full,
        )
    )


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


def compact_text(title: Title, *, plain: bool, director: bool = False) -> str:
    percent = imdb_percent(title.scores.imdb)
    lines = [
        heading_text(title),
        "",
        (
            f"{format_score_marker(title.scores.imdb)}  "
            f"{bar(percent, plain=plain, width=_BAR_WIDTH)}  "
            f"{format_percent(percent)}"
        ),
    ]
    if director:
        lines.extend(["", director_row(title)])
    links = text_links(title.imdb_id)
    if links:
        lines.extend(["", links])
    return "\n".join(lines)


def rich_compact(title: Title, *, director: bool) -> Group:
    percent = imdb_percent(title.scores.imdb)
    row = Table.grid(padding=(0, 2))
    row.add_column(no_wrap=True)
    row.add_column(no_wrap=True)
    row.add_column(no_wrap=True)
    row.add_row(
        score_badge(title.scores.imdb),
        colored_bar(percent, width=_BAR_WIDTH),
        Text(format_percent(percent), style=band(percent)),
    )
    blocks: list[Text | Table] = [
        Text(heading_text(title), style="bold"),
        Text(""),
        row,
    ]
    if director:
        blocks.extend([Text(""), Text(director_row(title), style="dim")])
    parts: list[Panel | Text] = [
        Panel(Group(*blocks), border_style="grey42", padding=(0, 1), expand=False)
    ]
    links = rich_links(title.imdb_id)
    if links is not None:
        footer = Text("  ")
        footer.append_text(links)
        parts.append(footer)
    return Group(*parts)


def text_card(title: Title, *, plot: str, plain: bool, director: bool = False) -> str:
    head = "  ".join(
        bit for bit in (title.title, title.year, title.rated, title.runtime) if bit
    )
    lines = [head]
    sub = _subtitle(title, include_director=not director)
    if sub:
        lines.append(sub)
    lines.append("")
    for row in score_rows(title, plain=plain):
        note = f"  {row.note}" if row.note else ""
        lines.append(f"{row.label:<16}{row.value:>5}  {row.graphic}{note}")
    if director:
        lines.extend(["", director_row(title)])
    shown = plot_text(title, plot)
    if shown:
        lines.extend(["", fill(shown, width=68)])
    links = text_links(title.imdb_id)
    if links:
        lines.extend(["", links])
    return "\n".join(lines)


def text_full(title: Title, *, plot: str, plain: bool, director: bool = False) -> str:
    lines = [heading_text(title)]
    meta = "  ·  ".join(
        bit for bit in (title.kind, title.rated, title.runtime) if bit
    )
    if meta:
        lines.append(meta)
    sub = _subtitle(title, include_director=not director)
    if sub:
        lines.append(sub)
    if title.actors:
        lines.append(f"{'Cast':<16}{title.actors}")
    lines.append("")
    for row in score_rows(title, plain=plain):
        note = f"  {row.note}" if row.note else ""
        lines.append(f"{row.label:<16}{row.value:>5}  {row.graphic}{note}")
    if director:
        lines.extend(["", director_row(title)])
    shown = plot_text(title, plot)
    if shown:
        lines.extend(["", fill(shown, width=68)])
    extras: list[str] = []
    if title.awards:
        extras.append(fill(title.awards, width=68))
    if title.box_office:
        extras.append(f"{'Box office':<16}{title.box_office}")
    if extras:
        lines.extend(["", *extras])
    links = text_links(title.imdb_id)
    if links:
        lines.extend(["", links])
    return "\n".join(lines)


def rich_card(
    title: Title,
    *,
    plot: str,
    width: int = _CARD_WIDTH,
    director: bool = False,
    full: bool = False,
) -> Panel:
    header = Text()
    if full:
        header.append(heading_text(title), style="bold")
    else:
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
    if full:
        meta = "  ·  ".join(
            bit for bit in (title.kind, title.rated, title.runtime) if bit
        )
        if meta:
            blocks.append(Text(meta, style="dim"))
    sub = _subtitle(title, include_director=not director)
    if sub:
        blocks.append(Text(sub, style="dim"))
    if full and title.actors:
        blocks.append(Text.assemble(("Cast", "bold"), "  ", (title.actors, "dim")))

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
    if director:
        blocks.append(Text(""))
        blocks.append(Text(director_row(title)))

    shown = plot_text(title, plot)
    if shown:
        blocks.append(Text(""))
        blocks.append(Text(shown))
    if full and (title.awards or title.box_office):
        blocks.append(Text(""))
        if title.awards:
            blocks.append(Text(title.awards, style="dim"))
        if title.box_office:
            blocks.append(Text.assemble(("Box office", "bold"), "  ", title.box_office))
    links = rich_links(title.imdb_id)
    if links is not None:
        blocks.append(Text(""))
        blocks.append(links)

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


def bar(percent: int | None, *, plain: bool, width: int = 10) -> str:
    on, off = ("#", "-") if plain else ("█", "░")
    if percent is None:
        return off * width
    filled = max(0, min(width, round(percent / 100 * width)))
    return on * filled + off * (width - filled)


def colored_bar(percent: int | None, *, width: int) -> Text:
    text = Text()
    if percent is None:
        text.append("░" * width, style="grey37")
        return text
    filled = max(0, min(width, round(percent / 100 * width)))
    text.append("█" * filled, style=band(percent))
    text.append("░" * (width - filled), style="grey37")
    return text


def score_badge(value: float | None) -> Text:
    label = f" {format_imdb(value)} "
    if value is None:
        return Text(label, style="dim")
    return Text(label, style="bold black on gold1")


def imdb_percent(score: float | None) -> int | None:
    """IMDb is out of 10, so 8.7 fills 87% of the bar."""
    if score is None:
        return None
    return max(0, min(100, round(score * 10)))


def format_score_marker(value: float | None) -> str:
    return f"[{format_imdb(value)}]"


def heading_text(title: Title) -> str:
    if title.year:
        return f"{title.title} ({title.year})"
    return title.title


def imdb_links(imdb_id: str) -> list[tuple[str, str]]:
    root = f"https://www.imdb.com/title/{imdb_id}"
    return [
        ("IMDb", f"{root}/"),
        ("Ratings", f"{root}/ratings/"),
        ("Reviews", f"{root}/reviews/"),
    ]


def text_links(imdb_id: str) -> str:
    if not imdb_id:
        return ""
    return "\n".join(f"{label:<8}{url}" for label, url in imdb_links(imdb_id))


def rich_links(imdb_id: str) -> Text | None:
    if not imdb_id:
        return None
    line = Text()
    for index, (label, url) in enumerate(imdb_links(imdb_id)):
        if index:
            line.append(" · ", style="grey58")
        line.append(label, style=Style(color="grey58", link=url))
    return line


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


def director_row(title: Title) -> str:
    return f"{'Director':<16}{title.director or 'n/a'}"


def _subtitle(title: Title, *, include_director: bool = True) -> str:
    bits = [title.genre]
    if include_director:
        bits.append(title.director)
    return "  ·  ".join(bit for bit in bits if bit)


def _write(text: str) -> None:
    sys.stdout.write(text)
    if not text.endswith("\n"):
        sys.stdout.write("\n")
