"""Stage 1, root node: the bound after the same number of cut rounds with each rule."""

from idCommon import (FEWEST_RAYS, IBLP, IDBC, RANDOM, SPARSEST, limitMemory, limits,
                      localSearch, mibsVersions, original, output)

limitMemory()
outputDir = output('stage1_root')
testSets = original(IBLP)
versions = mibsVersions()
root = {**IDBC, **localSearch(2, 0),
        'Alps_nodeLimit': 1,
        'Blis_cutPass': 20,
        # Do not stop before the last round if the bound stalls
        'Blis_tailOff': -1}
scenarios = {'today': {**root, **SPARSEST},
             'rays': {**root, **FEWEST_RAYS},
             'random': {**root, **RANDOM}}
commonParams, wallLimit = limits(600)

scheduler = "pbs"
qsubOptions = ["-q", "short", "-l", "nodes=1:ppn=1,walltime=01:15:00,pmem=15gb,vmem=15gb"]
