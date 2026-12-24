"""Stage 3 on instances that were not used to design these ideas, e.g., from BOBILib.
ID_NEW is their directory. The claim about a new default should rest on these."""

from idCommon import limitMemory, limits, mibsVersions, output, path
from stage3_iblp import scenarios

limitMemory()
outputDir = output('stage3_new')
testSets = {'new': path('ID_NEW')}
versions = mibsVersions()
commonParams, wallLimit = limits()
