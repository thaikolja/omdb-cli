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

import sys

from score.cli import main

sys.exit(main())
