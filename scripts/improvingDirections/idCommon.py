"""What the experiment configurations in this directory share. They are run with
coinbench (https://github.com/coin-or-tools/coinbench); see README.md.

Paths come from environment variables, so that nothing here depends on the machine:

  ID_MIBS    the mibs executable
  ID_DATA    the directory of the original test sets (iblpDen, interdDen, ...)
  ID_ORDERS  the directory of the reordered copies that permute.py writes
             (default: ID_DATA with '-orders' appended)
  ID_OUT     the output directory; each experiment gets its own subdirectory
  ID_TIME    the time limit in seconds (default: 3600). Only for trying things out
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

IBLP = ['iblpDen', 'iblpDen2', 'iblpFis', 'iblpZhang', 'iblpZhang2']
INTERDICTION = ['interdDen', 'interKpShi']
# The test sets with IBLPs that no setting solved in the results of the ID paper
IBLP_UNSOLVED = ['iblpDen2', 'iblpFis']

# Random orders of the rows and columns of every instance
ORDERS = range(1, 6)
MEMORY = 16 * 1024**3


def path(variable, default=None):
    value = os.environ.get(variable, default)
    if not value:
        raise SystemExit('Set %s (see README.md)' % variable)
    return os.path.abspath(os.path.expanduser(value))


def output(name):
    return os.path.join(path('ID_OUT'), name)


def mibsVersions():
    mibs = path('ID_MIBS')
    libs = [os.path.join(os.path.dirname(os.path.dirname(mibs)), 'lib')]
    if os.environ.get('LD_LIBRARY_PATH'):
        libs.append(os.environ['LD_LIBRARY_PATH'])
    return {'mibs': {'solver': 'mibs', 'exe': mibs,
                     'env': {'LD_LIBRARY_PATH': os.pathsep.join(libs)}}}


def limits(seconds=None):
    """The common parameters and the time after which coinbench kills a run. MibS
    checks its time limit itself, but not inside every LP or lower-level solve."""
    timeLimit = int(os.environ.get('ID_TIME', 3600))
    if seconds is not None:
        timeLimit = min(timeLimit, seconds)
    return {'mibs': {'Alps_timeLimit': timeLimit}}, timeLimit + 300


def limitMemory():
    """Limit the memory of this process, and so of the runs that coinbench starts. A
    run that exceeds it ends with status MEM. macOS does not support this limit."""
    if sys.platform.startswith('linux'):
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (MEMORY, MEMORY))


# ------------------------------------------------------------------------------
# Test sets
# ------------------------------------------------------------------------------

def listFile(dataset, which):
    """The list of the instances that were solved in the results of the ID paper by at
    least one setting (which = 'solved'), or by none (which = 'unsolved')."""
    return os.path.join(HERE, 'lists', '%s-%s.txt' % (dataset, which))


def ordersDir():
    return path('ID_ORDERS', path('ID_DATA') + '-orders')


def reordered(datasets):
    """The solved instances, once per random order. All instances come once before any
    comes twice, so a partial run is already a complete experiment on fewer orders."""
    return {'%s-p%d' % (d, p): os.path.join(ordersDir(), '%s-p%d' % (d, p))
            for p in ORDERS for d in datasets}


def original(datasets):
    return {d: os.path.join(path('ID_DATA'), d) for d in datasets}


# ------------------------------------------------------------------------------
# Settings of MibS
# ------------------------------------------------------------------------------

def localSearch(k, minDepth):
    """IDICs from the local search with at most k unit steps, below depth minDepth"""
    return {'MibS_improvingDirectionType': 1,
            'MibS_maxNeighborhoodSize': k,
            'MibS_maxFeasImprovingDirections': 10,
            'MibS_useLocalSearchDepthLb': minDepth,
            'MibS_useLocalSearchDepthUb': 10000}


# idB&C of the ID paper: fractional branching, no cuts but IDICs, and bilevel
# feasibility checked only by looking for an improving direction
IDBC = {'MibS_branchStrategy': 0,
        'MibS_useImprovingDirectionOracle': 1,
        'MibS_turnOffDefaultCuts': 1,
        'MibS_useImprovingSolutionIC': 0,
        'MibS_useImprovingDirectionIC': 1,
        'MibS_solveSecondLevelWhenXYVarsInt': 0,
        'MibS_solveSecondLevelWhenXVarsInt': 0,
        'MibS_solveSecondLevelWhenLVarsFixed': 0,
        'MibS_solveSecondLevelWhenLVarsInt': 0,
        'MibS_solveSecondLevelEveryIteration': 0,
        'MibS_computeBestUBWhenXVarsInt': 0,
        'MibS_computeBestUBWhenLVarsInt': 0,
        'MibS_computeBestUBWhenLVarsFixed': 0}

# On interdiction problems, 1.3 generates no MILP cuts by default. The version of the
# ID paper did
IDBC_INTERDICTION = dict(IDBC, MibS_milpCutStrategy=1)

# The full solver
MIBS = {'MibS_useImprovingDirectionOracle': 0}
MIBS_IDIC = dict(MIBS, MibS_useImprovingDirectionIC=1)

SPARSEST = {'MibS_improvingDirectionChoice': 0}
FEWEST_RAYS = {'MibS_improvingDirectionChoice': 1}
RANDOM = {'MibS_improvingDirectionChoice': 2}
POOL = {'MibS_useImprovingDirectionPool': 1,
        'MibS_maxImprovingDirectionPoolSize': 50}
# Only directions found above depth 10 enter the pool
FROZEN_POOL = dict(POOL, MibS_improvingDirectionPoolDepthUb=9)
REPAIR = {'MibS_localSearchType': 1}

# The settings of Stage 2: how IDICs are found, chosen and reused. The numbers are the
# rows of the table in the note
SETTINGS = {
    '01-today': {**localSearch(2, 10), **SPARSEST},
    '02-rays': {**localSearch(2, 10), **FEWEST_RAYS},
    '03-random': {**localSearch(2, 10), **RANDOM},
    '04-today-pool': {**localSearch(2, 10), **SPARSEST, **POOL},
    '05-rays-pool': {**localSearch(2, 10), **FEWEST_RAYS, **POOL},
    '06-rays-frozen': {**localSearch(2, 10), **FEWEST_RAYS, **FROZEN_POOL},
    '07-rays-alldepths': {**localSearch(2, 0), **FEWEST_RAYS},
    '08-rays-pool-alldepths': {**localSearch(2, 0), **FEWEST_RAYS, **POOL},
    '09-k3-rays': {**localSearch(3, 10), **FEWEST_RAYS, **REPAIR},
    '10-k5-rays': {**localSearch(5, 10), **FEWEST_RAYS, **REPAIR},
    '11-milp': {'MibS_improvingDirectionType': 0},
    # Rows 9 and 10 change both k and the search with respect to row 2, and this one
    # separates the two
    '12-k2-rays-repair': {**localSearch(2, 10), **FEWEST_RAYS, **REPAIR},
    # Rows 12 and 9 with the pool
    '13-k2-rays-repair-pool': {**localSearch(2, 10), **FEWEST_RAYS, **REPAIR, **POOL},
    '14-k3-rays-repair-pool': {**localSearch(3, 10), **FEWEST_RAYS, **REPAIR, **POOL},
}
BASELINE = '01-today'
