# score-cli

[![Python](https://img.shields.io/badge/python-%3E%3D3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/downloads/) [![License: MIT](https://img.shields.io/badge/license-MIT-2ea44f)](LICENSE) [![CI](https://img.shields.io/github/actions/workflow/status/thaikolja/score/ci.yml?branch=dev&label=ci)](https://github.com/thaikolja/score/actions) [![Version](https://img.shields.io/badge/version-0.1.0-ff8c00)](https://github.com/thaikolja/score)

Look up IMDb, Rotten Tomatoes, and Metacritic scores from the terminal. The `score` command lets you fetch a title live from [OMDb](https://www.omdbapi.com/) and prints a compact score: the title and year, an IMDb bar, and links to the movie. Customize as you wish by using flags.

Learn how to get the most out of this little tool: https://docs.kolja-nolte.com/score-cli. Seriously.

**Table of Contents**

[TOC]

## Quick Start

### Install CLI

```python
# Install via pipx (recommended)
pipx install score-cli

# or clone the source code
git clone https://github.com/thaikolja/score-cli.git

# and create a Python environment and install it from there
python3 -m venv .venv && source .venv/bin/activate && pip install .
```

In the same terminal session, run the `score` command.

```bash	
# Get the score(s) of "The Matrix", as an example
score "The Matrix"
```

Done. Use `score --help` to see all CLI features.

> [!NOTE]
>
> But wait! There's *so much more* you can do with this simple CLI. Use it as a RESTful API endpoint; use Shortcuts on iOS to prompt for the movie title and get the score, or integrate it anywhere else. Install it and see the few examples below, or – recommended – dive into [the documentation](http://docs.kolja-nolte.com/score-cli) for the fully featured list and examples.

## Installation

Instructions are for macOS, but will also work on Linux. See the [documentation](http://docs.kolja-nolte.com/score-cli) for Windows. This CLI was developed in Python v3.15 and is backward-compatible with Python v3.10 and later. You, obviously, need the Python interpreter on your system.

### Requirements

- Python v3.10 or later
- `pip` (comes with Python)
- [OMDb API key](https://www.omdbapi.com/apikey.aspx) (free)

Store the API key system-wide in `~/.zshrc` (macOS) or `~./bashrc` (Linux). This is the recommended setup.

```python
export OMDB_API_KEY="your-key"
```

You can also append `--api-key` to every command call.

```bash
export OMDB_API_KEY="your-key"
```

### Git

### Development

If you plan to use the binary `score` with custom scripts, or just want to look around, use Git to create an executable file from the source code.

```bash
# Clone into your home directory
cd ~ && git clone https://github.com/thaikolja/score-cli

# Set up the environment
cd score && python3 -m venv .venv && source .venv/bin/activate

# Run a temporary binary
python3 -m pip install ".[dev]"
```

You can now run `score <title or IMDb ID>` from the activated environment.

### System-Wide Executable

Run the following command. It will create a single executable file in your Python environment. You can copy this executable to your system path (example here: accessible from anywhere).

```bash
# Create the executable from the cloned directory
pip install .

# Copy the created file to make it available from anywhere on your system
sudo cp "$(command -v score)" /usr/local/bin/score
```

You can now run `score` from *anywhere*. Check with `score -v`. If you see an error, make sure the executable directory is in your system path. You can check this by looking up `echo $PATH` in your terminal.

## Usage

Here are some basic examples of how to use `score` in the CLI. Don't forget that you can use it almost anywhere. You can find these details in the [documentation](http://docs.kolja-nolte.com/score-cli).

```bash
# Simple, with all defaults
score 'The Matrix'

# or with IMDb ID
score tt0133093 

# A movie named "Dune" from the year 2021 – not from a different year
score Dune --year 2021

# Get a table with all relevant information for movies containing "matrix" in their title
score --search matrix

# Narrow down the search to a season and episode of a series
score "The Office" --season 1 --episode 1
```

These are just a few examples of how to use `score`. Check the documentation for usage in iOS and Android, APIs, and more.

**Output of `score 'The Matrix'`**:

<img src="https://p.ipic.vip/kt5aw5.jpg" alt="Example of a fetched movie rating" width="100%" />

**Output of the `--help` command**:

<img src="https://p.ipic.vip/olf5l2.jpg" alt="score-cli's help page" width="100%" />

## Flags

For every command, you can use the following flags to customize how the script behaves. This is how you run it.

```bash
score <Movie title or IMDb ID> <Flags> 
```

| Flag | What it does |
| --- | --- |
| `title` | Title words, or an IMDb ID (`tt0133093`). Optional when `--id` is set. |
| `-y, --year` | Release year, to separate remakes. |
| `-t, --type` | `movie`, `series`, or `episode`. |
| `-i, --id` | IMDb id (`tt0133093`). This wins over the title. |
| `--season` | Series season lookup. |
| `--episode` | Episode number of a series (requires `--season`). |
| `-s, --search` | Find movies and shows matching your query string. |
| `-d, --director` | Include the director(s) when showing the score. |
| `-p, --plot` | IMDB's plot. Use `short` (default), `full,` or `off`. |
| `-f, --format` | `compact` (default), `card`, or `full`. |
| `-q, --quiet` | Three scores only: IMDb, Rotten Tomatoes, Metacritic. |
| `-Q`, `--quiter` | Only show IMDB's score as a float number. |
| `--json` | Parsed scores as JSON. This is **not** the raw OMDb response. |
| `--plain` | ASCII stars and bars. |
| `--no-color` | Disable color. |
| `--open` | Open the IMDb page after a successful lookup. |
| `--timeout` | HTTP timeout in seconds. Default: `8`. |
| `--api-key` | Override `OMDB_API_KEY` for this run. |
| `--cache` | Turn on Redis, then SQLite. |
| `--refresh` | Skip the cached copy and store a new one. |
| `--cache-ttl` | Cache lifetime in seconds. Default: `86400`. |
| `--cache flush` | Clear the cache, wherever it is stored. |
| `--verbose` | Print the request URL (without the key) and cache status. |
| `-v, --version` | Print the tool's version number as `score vX.X.X`. |

## Contributors

1. **Kolja Nolte** / [@thaikolja](https://github.com/thaikolja) (kolja.nolte@gmail.com ): Project lead.

## License

Released under the MIT License. Copyright 2026-2027 Kolja Nolte. The full text is in [LICENSE](LICENSE).
