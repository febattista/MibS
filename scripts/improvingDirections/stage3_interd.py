"""Stage 3 on interdiction problems: do IDICs add anything to the specialized cuts, which
are all that MibS uses there by default?"""

from idCommon import (BASELINE, INTERDICTION, MIBS, MIBS_IDIC, SETTINGS, limitMemory,
                      limits, mibsVersions, output, reordered)

# The best setting of Stage 2 on interdiction problems: change it once Stage 2 is done
BEST = '05-rays-pool'

limitMemory()
outputDir = output('stage3_interd')
testSets = reordered(INTERDICTION)
versions = mibsVersions()
scenarios = {'default': MIBS,
             'idic-' + BASELINE: {**MIBS_IDIC, **SETTINGS[BASELINE]},
             'idic-' + BEST: {**MIBS_IDIC, **SETTINGS[BEST]}}
commonParams, wallLimit = limits()

scheduler = "pbs"
qsubOptions = ["-q", "short", "-l", "nodes=1:ppn=1,walltime=01:15:00,pmem=15gb,vmem=15gb"]
