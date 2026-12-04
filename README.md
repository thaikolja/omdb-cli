# score

[![Python](https://img.shields.io/badge/python-%3E%3D3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f)](LICENSE)
[![CI](https://img.shields.io/github/actions/workflow/status/thaikolja/score/ci.yml?branch=dev&label=ci)](https://github.com/thaikolja/score/actions)
[![Version](https://img.shields.io/badge/version-0.1.0-ff8c00)](https://github.com/thaikolja/score)

Look up IMDb, Rotten Tomatoes, and Metacritic scores from the terminal. `score` fetches a title live from [OMDb](https://www.omdbapi.com/) and prints a short card.

Released under the MIT License. Copyright 2026 Kolja Nolte.

## Install

Python 3.11 or newer. Developed on 3.15.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

The install creates a `score` executable. To put it on a system path later, install with the interpreter you want the script to keep using, then copy it:

```bash
python3 -m pip install .
sudo cp "$(command -v score)" /usr/local/bin/score
```

The copy keeps the shebang of that install. If the shebang points at a virtualenv, moving the file does not move the packages with it. `pipx install .` avoids that and still gives you a `score` command on `PATH`.

## Setup

The API key comes from the environment. Add this to `~/.zshrc`:

```bash
export OMDB_API_KEY="your-key"
```

Optional, for `--cache`:

```bash
export SCORE_REDIS_URL="redis://localhost:6379/0"
export SCORE_CACHE_PATH="$HOME/.cache/score/score.sqlite"
```

Redis is optional: `python -m pip install -e ".[cache]"`. If Redis is down or not installed, `--cache` uses SQLite. Caching stays off until you pass `--cache`.

## Usage

```bash
score The Matrix
score Dune --year 2021
score --id tt0133093
score --search matrix
score "The Office" --season 1 --episode 1
```

OMDb's free key often leaves Rotten Tomatoes blank. The row stays so a missing score is obvious.

## Flags

| Flag | What it does |
| --- | --- |
| `title` | Title words, joined. Optional when `--id` is set. |
| `-y, --year` | Release year, to separate remakes. |
| `-t, --type` | `movie`, `series`, or `episode`. |
| `-i, --id` | IMDb id (`tt0133093`). This wins over the title. |
| `--season`, `--episode` | Episode lookup. An episode needs a season. |
| `-s, --search` | List matches (title, year, type, id). No score card. |
| `-p, --plot` | `short` (default), `full`, or `off`. |
| `-f, --format` | `card` (default) or `compact` (one line). |
| `-q, --quiet` | Three scores only: IMDb, Rotten Tomatoes, Metacritic. |
| `--json` | Parsed scores as JSON. This is not the raw OMDb document. |
| `--plain` | ASCII stars and bars. |
| `--no-color` | Disable color. |
| `--open` | Open the IMDb page after a successful lookup. |
| `--timeout` | HTTP timeout in seconds. Default: 8. |
| `--api-key` | Override `OMDB_API_KEY` for this run. |
| `--cache` | Turn on Redis, then SQLite. |
| `--refresh` | Skip the cached copy and store a new one. |
| `--cache-ttl` | Cache lifetime in seconds. Default: 86400. |
| `--verbose` | Print the request URL (without the key) and cache status. |
| `-V, --version` | Print `score 0.1.0`. |

## Cache

Every lookup is live unless you pass `--cache`. The cache tries Redis at `SCORE_REDIS_URL` (default `redis://localhost:6379/0`, 0.4s connect timeout) and falls back to SQLite at `SCORE_CACHE_PATH` (default `~/.cache/score/score.sqlite`). `--refresh` forces a new fetch and updates the entry. Expired rows are dropped on read.

## License

Released under the MIT License. Copyright 2026 Kolja Nolte. The full text is in [LICENSE](LICENSE).
