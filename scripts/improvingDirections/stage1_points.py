"""Stage 1, single cuts: at the same LP points and with the same candidates, compare the
cuts that each rule would choose. The search follows today's rule, and at every tenth
point MibS prints the measures of all candidates and the bound that each cut gives."""

from idCommon import (IBLP, IDBC, INTERDICTION, SPARSEST, limitMemory, limits,
                      localSearch, mibsVersions, original, output)

limitMemory()
outputDir = output('stage1_points')
testSets = original(IBLP + INTERDICTION)
versions = mibsVersions()
scenarios = {'points': {**IDBC, **localSearch(2, 0), **SPARSEST,
                        'MibS_logImprovingDirectionFreq': 10}}
commonParams, wallLimit = limits(120)

scheduler = "pbs"
qsubOptions = ["-q", "short", "-l", "nodes=1:ppn=1,walltime=01:15:00,pmem=15gb,vmem=15gb"]
