"""Stage 2 on IBLPs: the repair search with the pool, to see whether it adds anything to
05-rays-pool. Row 13 differs from row 5 only in the search, and row 14 from row 13 only in
k. Everything else is as in stage2_iblp.py, and the results go next to its results."""

from stage2_iblp import *
from idCommon import IDBC, POOL, SETTINGS

scenarios = {"13-k2-rays-repair-pool": {**IDBC, **SETTINGS["12-k2-rays-repair"], **POOL},
             "14-k3-rays-repair-pool": {**IDBC, **SETTINGS["09-k3-rays"], **POOL}}
