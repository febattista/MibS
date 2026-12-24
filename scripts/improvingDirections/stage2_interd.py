"""Stage 2 on interdiction problems: the starred rows of the table in the note."""

from idCommon import (IDBC_INTERDICTION, INTERDICTION, SETTINGS, limitMemory, limits,
                      mibsVersions, output, reordered)

limitMemory()
outputDir = output('stage2_interd')
testSets = reordered(INTERDICTION)
versions = mibsVersions()
scenarios = {name: {**IDBC_INTERDICTION, **SETTINGS[name]}
             for name in ('01-today', '02-rays', '05-rays-pool', '07-rays-alldepths',
                          '08-rays-pool-alldepths')}
commonParams, wallLimit = limits()
