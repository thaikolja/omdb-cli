# OMDb CLI

[![Python](https://img.shields.io/badge/python-%3E%3D3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/) [![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f)](LICENSE) [![CI](https://img.shields.io/github/actions/workflow/status/thaikolja/omdb-cli/ci.yml?branch=main&label=ci)](https://github.com/thaikolja/omdb-cli/actions) [![Version](https://img.shields.io/badge/version-0.1.0-ff8c00)](https://github.com/thaikolja/omdb-cli)

Look up IMDb, Rotten Tomatoes, and Metacritic scores from the terminal.

OMDb CLI fetches a title or an IMDb id from [OMDb](https://www.omdbapi.com/) and prints a short score card: the title and year, an IMDb bar, and links to the movie. The command is `score`.

## Install

Requires Python 3.11 or newer.

The PyPI package is `omdb-score`. It installs the `score` command. The names `omdb-cli`, `score`, and `score-cli` on PyPI are unrelated projects.

```bash
pipx install omdb-score
```

Redis support is optional:

```bash
pipx install "omdb-score[cache]"
```

Or from a clone:

```bash
git clone https://github.com/thaikolja/omdb-cli.git
cd omdb-cli
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
```

Check the command:

```bash
score -V
```

That prints `score 0.1.0`.

## API key

Create a free key at <https://www.omdbapi.com/apikey.aspx> and export it:

```bash
export OMDB_API_KEY="your-key"
```

`--api-key` overrides that variable for one run. The key is sent to OMDb. It is left out of errors and out of the URL printed by `--verbose`. The environment variable keeps it out of shell history.

OMDb's free tier allows 1,000 requests a day. `--cache` stores responses so a repeat lookup does not spend that quota.

## Usage

```bash
score "The Matrix"
score tt0133093
score "https://www.imdb.com/title/tt0133093/"
score "The Matrix" --year 1999
score Dune --year 2021
score --search matrix
score "The Office" --season 1 --episode 1
score "The Matrix" --format full --director
score "The Matrix" --quiet
score "The Matrix" --json
```

On a terminal, the default is a short panel with the title, the IMDb score, a bar, and links. A pipe, `--plain`, or `NO_COLOR` prints the same facts as text:

```text
The Matrix (1999)

[8.7]  █████████████████░░░  87%

IMDb    https://www.imdb.com/title/tt0133093/
Ratings https://www.imdb.com/title/tt0133093/ratings/
Reviews https://www.imdb.com/title/tt0133093/reviews/
```

`--quiet` prints the three scores only:

```text
8.7  83%  73
```

## Flags

| Flag | What it does |
| --- | --- |
| `title` | Title words, an IMDb id (`tt0133093`), or an IMDb title URL. Optional when `--id` is set. |
| `-y, --year` | Release year, to separate remakes. |
| `-t, --type` | `movie`, `series`, or `episode`. |
| `-i, --id` | IMDb id (`tt0133093`). This wins over the title. |
| `--season` | Season number. Pair it with `--episode` to score one episode. |
| `--episode` | Episode number. Requires `--season`. |
| `-s, --search` | List titles that match the query. |
| `-d, --director` | Print the director on its own line. |
| `-p, --plot` | `short` (default), `full`, or `off`. |
| `-f, --format` | `compact` (default), `card`, or `full`. |
| `-q, --quiet` | Three scores only: IMDb, Rotten Tomatoes, Metacritic. |
| `--json` | Parsed title or search hits as JSON. This is not the raw OMDb response. |
| `--plain` | ASCII stars and bars. |
| `--no-color` | Disable color. An empty or set `NO_COLOR` variable does the same. |
| `--open` | Open the IMDb page after a successful lookup. |
| `--timeout` | HTTP timeout in seconds. Default: `8`. |
| `--api-key` | Override `OMDB_API_KEY` for this run. |
| `--cache` | Read and write a cache. Redis if it answers, otherwise SQLite. |
| `--refresh` | Skip the cached copy and store a new one. |
| `--cache-ttl` | Cache lifetime in seconds. Default: `86400`. |
| `--verbose` | Print the request URL, without the key, and the cache status. |
| `-V, --version` | Print the version. |

`--format full` adds the cast, awards, and box office. `--format card` prints the main details and all three scores.

## Cache

Caching is off unless you pass `--cache` or `--refresh`.

Redis is used when the `redis` package is installed and `SCORE_REDIS_URL` accepts a connection. The default URL is `redis://localhost:6379/0`. Otherwise scores are stored in `~/.cache/score/score.sqlite`. Set `SCORE_CACHE_PATH` to move that file.

A cache that cannot be read or written does not hide a score that was just fetched.

## Development

```bash
python -m pip install -e ".[dev]"
ruff check .
ruff format --check .
pytest
```

## License

Released under the MIT License. Copyright 2026 Kolja Nolte. The full text is in [LICENSE](https://github.com/thaikolja/omdb-cli/blob/main/LICENSE).
