"""Stage 2 on interdiction problems: today's rule with the pool, to see what fewest rays adds
to it. Everything else is as in stage2_interd.py, and the results go next to its results."""

from stage2_interd import *
from idCommon import IDBC_INTERDICTION, SETTINGS

scenarios = {"04-today-pool": {**IDBC_INTERDICTION, **SETTINGS["04-today-pool"]}}
