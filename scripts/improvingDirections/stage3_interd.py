"""Stage 3 on interdiction problems: do IDICs add anything to the specialized cuts, which
are all that MibS uses there by default?"""

from idCommon import (BASELINE, INTERDICTION, MIBS, MIBS_IDIC, SETTINGS, limitMemory,
                      limits, mibsVersions, output, reordered)

# The setting proposed as the default after Stage 2: fewest rays without the pool, as in
# '02-rays', but with the repair search and k = 3. It was not in Stage 2. On 226 instances
# in one order, it took 0.95 of the time of '02-rays'
BEST = '09-k3-rays'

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
