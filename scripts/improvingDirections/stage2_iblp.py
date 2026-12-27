"""Stage 2 on IBLPs: idB&C, one change at a time."""

from idCommon import (IBLP, IDBC, SETTINGS, limitMemory, limits, mibsVersions, output,
                      reordered)

limitMemory()
outputDir = output('stage2_iblp')
testSets = reordered(IBLP)
versions = mibsVersions()
scenarios = {name: {**IDBC, **s} for name, s in SETTINGS.items()}
commonParams, wallLimit = limits()

scheduler = "pbs"
qsubOptions = ["-q", "short", "-l", "nodes=1:ppn=1,walltime=01:15:00,pmem=15gb,vmem=15gb"]
