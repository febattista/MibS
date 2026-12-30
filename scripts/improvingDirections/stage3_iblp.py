"""Stage 3 on IBLPs: the full solver. The solved instances run in every order, to compare
times. The others run once, to compare gaps."""

from idCommon import (BASELINE, IBLP, IBLP_UNSOLVED, MIBS, MIBS_IDIC, SETTINGS,
                      limitMemory, limits, listFile, mibsVersions, original, output,
                      reordered)

# The setting proposed as the default after Stage 2. There, k = 3 and k = 2 were equally
# good with the pool, and k = 3 is better on interdiction problems
BEST = '14-k3-rays-repair-pool'

limitMemory()
outputDir = output('stage3_iblp')
testSets = {**reordered(IBLP), **original(IBLP_UNSOLVED)}
instanceLists = {d: listFile(d, 'unsolved') for d in IBLP_UNSOLVED}
versions = mibsVersions()
# Unlike in the ID paper, the default of 1.3 already generates IDICs on pure integer
# IBLPs, from the directions that the MILP finds
scenarios = {'default': MIBS,
             'idic-' + BASELINE: {**MIBS_IDIC, **SETTINGS[BASELINE]},
             'idic-' + BEST: {**MIBS_IDIC, **SETTINGS[BEST]}}
commonParams, wallLimit = limits()

scheduler = "pbs"
qsubOptions = ["-q", "short", "-l", "nodes=1:ppn=1,walltime=01:15:00,pmem=15gb,vmem=15gb"]
