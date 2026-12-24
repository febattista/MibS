"""Tables for the experiments in this directory (see README.md). It reads the outputs
below ID_OUT.

    python analyze.py points                  Stage 1, single cuts
    python analyze.py root                    Stage 1, root node
    python analyze.py compare EXPERIMENT      Stages 2 and 3, e.g. stage2_iblp
"""

import argparse
import collections
import math
import os
import re

import numpy as np
import pandas as pd
from coinbench import results
from coinbench.reference import readSolu
from coinbench.solvers.base import LIMITS, SOLVED

from idCommon import BASELINE, HERE, IBLP_UNSOLVED, output

TIME_SHIFT = 1.0        # seconds
NODE_SHIFT = 10.0
RESAMPLES = 10000

POOL = re.compile(r'^Improving direction pool (\d+) successful out of (\d+)', re.M)


def interval(x):
    """The mean of x, with one value per instance, and its 95% bootstrap interval."""
    x = np.asarray(x, dtype=float)
    if len(x) == 0:
        return math.nan, math.nan, math.nan
    rng = np.random.default_rng(1)
    means = [rng.choice(x, len(x)).mean() for _ in range(RESAMPLES)]
    return (x.mean(), *np.percentile(means, [2.5, 97.5]))


def ratio(x):
    """The same for the ratio whose logarithms are x, as text."""
    return '%.2f [%.2f, %.2f]' % tuple(math.exp(v) for v in interval(x))


def difference(x):
    return '%+.2f [%+.2f, %+.2f]' % interval(x)


def load(experiment):
    """The table of all runs of an experiment, with the setting as label."""
    root = os.path.join(output(experiment), 'mibs')
    if not os.path.isdir(root):
        raise SystemExit('no results in %s' % root)
    runs = {s: os.path.join(root, s) for s in sorted(os.listdir(root))
            if os.path.isdir(os.path.join(root, s))}
    df = results.load(runs, quiet=True)
    if df.empty:
        raise SystemExit('no results in %s' % root)
    if df.build.nunique() > 1:
        print('WARNING: the outputs come from %d different builds' % df.build.nunique())
    df['dataset'] = df.testset.str.replace(r'-p\d+$', '', regex=True)
    df['reordered'] = df.testset != df.dataset
    df['solved'] = df.status.isin(SOLVED)
    df['path'] = [os.path.join(root, r.label, r.testset, r.instance + '.out')
                  for r in df.itertuples()]
    failed = df[~df.solved & ~df.status.isin(LIMITS)]
    for r in failed.itertuples():
        print('failed: %s %s/%s: %s' % (r.label, r.testset, r.instance, r.status))
    return df


def show(rows, title):
    print('\n%s\n' % title)
    print(pd.DataFrame(rows).to_string(index=False))


def pairs(df, base, setting):
    """The runs of both settings on the same instance and order, side by side"""
    keys = ['dataset', 'instance', 'testset']
    columns = keys + ['solved', 'time', 'nodes', 'pdgap', 'rootgap']
    a, b = (df.loc[df.label == s, [c for c in columns if c in df]]
            for s in (base, setting))
    return a.merge(b, on=keys, suffixes=('0', ''))


# ------------------------------------------------------------------------------
# Stages 2 and 3
# ------------------------------------------------------------------------------

def solvedTable(df, base):
    """Times and nodes on the instances that run in several orders"""
    rows = []
    for s in df.label.unique():
        p = pairs(df, base, s)
        by = p.groupby(['dataset', 'instance'])
        time = np.log((p.time + TIME_SHIFT) / (p.time0 + TIME_SHIFT))
        time = time.groupby([p.dataset, p.instance]).mean()
        both = p[p.solved & p.solved0]
        nodes = np.log((both.nodes + NODE_SHIFT) / (both.nodes0 + NODE_SHIFT))
        nodes = nodes.groupby([both.dataset, both.instance]).mean()
        # An instance counts as solved if it is in at least half of its orders
        now, before = by.solved.mean() >= 0.5, by.solved0.mean() >= 0.5
        lost, gained = (before & ~now).sum(), (now & ~before).sum()
        better = interval(time)[2] < 0 and lost == 0
        rows.append({'setting': s, 'instances': len(by), 'runs': len(p),
                     'solved runs': p.solved.sum(), 'lost': lost, 'gained': gained,
                     'time ratio': ratio(time) if s != base else '1',
                     'node ratio': ratio(nodes) if s != base else '1',
                     'better': 'yes' if better else ''})
    show(rows, 'Solved instances, against %s. A ratio below 1 is an improvement; '
               '95%% bootstrap interval' % base)
    if len(df.dataset.unique()) > 1:
        rows = []
        for s in df.label.unique():
            if s == base:
                continue
            row = {'setting': s}
            for d, p in pairs(df, base, s).groupby('dataset'):
                time = np.log((p.time + TIME_SHIFT) / (p.time0 + TIME_SHIFT))
                row[d] = ratio(time.groupby(p.instance).mean())
            rows.append(row)
        show(rows, 'Time ratio by test set')


def unsolvedTable(df, base):
    """Final gaps on the instances that run once"""
    rows = []
    for s in df.label.unique():
        p = pairs(df, base, s)
        rows.append({'setting': s, 'instances': len(p), 'solved': p.solved.sum(),
                     'mean gap %': '%.2f' % (100 * p.pdgap.mean()),
                     'difference': difference(100 * (p.pdgap - p.pdgap0))
                     if s != base else '0',
                     'smaller': (p.pdgap < p.pdgap0 - 1e-4).sum(),
                     'larger': (p.pdgap > p.pdgap0 + 1e-4).sum()})
    show(rows, 'Final gap on the instances that no setting solved in the ID paper, '
               'against %s' % base)


def searchTable(df):
    """How often the pool, the local search and the MILP find a direction"""
    rows = []
    for s, g in df.groupby('label', sort=False):
        pool = collections.Counter()
        for path in g.path:
            for success, calls in POOL.findall(results.read(path)):
                pool.update(success=int(success), calls=int(calls))
        row = {'setting': s}
        found = {'pool': (pool['success'], pool['calls'])}
        for name, column in (('local search', 'id_ls'), ('MILP', 'id_milp')):
            if column + '_calls' in g:
                found[name] = (g[column + '_success'].sum(), g[column + '_calls'].sum())
        for name, (success, calls) in found.items():
            row[name + ' calls'] = int(calls)
            row[name + ' found %'] = '%.1f' % (100 * success / calls) if calls else '-'
        rows.append(row)
    show(rows, 'Searches for a direction')


def compare(experiment, base):
    df = load(experiment)
    if base is None:
        base = BASELINE if BASELINE in set(df.label) else 'default'
    if base not in set(df.label):
        raise SystemExit('no results for %s' % base)
    limit = pd.to_numeric(df.timelimit).max()
    df['time'] = df.cpu.where(df.solved, limit).clip(upper=limit)
    # Instances that run once and are not in the lists of unsolved ones are new ones
    once = df.dataset.isin(IBLP_UNSOLVED) & ~df.reordered
    if (~once).any():
        solvedTable(df[~once], base)
    if once.any():
        unsolvedTable(df[once], base)
    searchTable(df)


# ------------------------------------------------------------------------------
# Stage 1
# ------------------------------------------------------------------------------

def root():
    """The gap at the root after the same number of cut rounds"""
    df = load('stage1_root')
    known = {name: value for name, (tag, value)
             in readSolu(os.path.join(HERE, 'lists', 'known.solu')).items()}
    df = df[df.instance.isin(known)].copy()
    best = df.instance.map(known)
    bound = df.bound.where(df.solved, df.rootbound)
    df['rootgap'] = (100 * (best - bound) / best.abs().clip(lower=1)).clip(lower=0)
    df = df[df.rootgap.notna()]
    rows = []
    for s in ('today', 'rays', 'random'):
        p = pairs(df, 'today', s)
        rows.append({'choice': s, 'instances': len(p),
                     'mean gap %': '%.2f' % p.rootgap.mean(),
                     'median gap %': '%.2f' % p.rootgap.median(),
                     'difference': difference(p.rootgap - p.rootgap0)
                     if s != 'today' else '0',
                     'smaller': (p.rootgap < p.rootgap0 - 1e-4).sum(),
                     'larger': (p.rootgap > p.rootgap0 + 1e-4).sum()})
    show(rows, 'Root gap to the best known value after the same number of rounds')


def shares(values):
    """values / max(values). A cut that blocks no ray has infinite depth, and one that
    makes the LP infeasible an infinite bound change. Both prune the node, the best that
    can happen, so then the other cuts get 0."""
    best = max(values)
    return [float(v == best) if best == math.inf else max(v, 0) / best for v in values]


def readPoints(path):
    """The candidates of every point, as (blocked rays, share of the largest depth, share
    of the largest bound change). Points where no cut moves the bound are left out."""
    points = collections.defaultdict(list)
    with open(path, errors='replace') as f:
        for line in f:
            t = line.split()
            # The last line may be incomplete if the run was killed
            if len(t) == 12 and t[0] == 'IDCAND':
                points[t[1]].append((int(t[3]), int(t[8]), float(t[9]),
                                     float(t[11]) - float(t[10])))
    for candidates in points.values():
        _, blocked, depth, change = zip(*sorted(candidates))
        if max(change) > 1e-7:
            yield list(zip(blocked, shares(depth), shares(change)))


def points():
    """What the cut of each rule does at the same points"""
    df = load('stage1_points')
    # The first candidate is the sparsest one, i.e., today's choice
    rules = {'today': lambda c: c[0],
             'fewest rays': lambda c: min(c, key=lambda w: (w[0], -w[1])),
             'deepest': lambda c: max(c, key=lambda w: w[1]),
             'random': lambda c: tuple(np.mean(c, axis=0))}
    for group, names in (('IBLPs', ~df.dataset.str.startswith('inter')),
                         ('interdiction problems', df.dataset.str.startswith('inter'))):
        means = collections.defaultdict(list)
        total = 0
        for path in df[names].path:
            chosen = [{r: f(c) for r, f in rules.items()} for c in readPoints(path)]
            total += len(chosen)
            for r in rules if chosen else ():
                means[r].append(np.mean([c[r] for c in chosen], axis=0))
        if not total:
            continue
        rows = []
        for r in rules:
            blocked, depth, share = np.transpose(means[r])
            today = np.transpose(means['today'])[2]
            rows.append({'rule': r, 'blocked rays': '%.1f' % blocked.mean(),
                         '% of largest depth': '%.1f' % (100 * depth.mean()),
                         '% of largest bound change': '%.1f' % (100 * share.mean()),
                         'difference': difference(100 * (share - today))
                         if r != 'today' else '0'})
        show(rows, 'Single cuts on %s: %d points of %d instances, each instance with the '
                   'same weight' % (group, total, len(means['today'])))


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('points')
    commands.add_parser('root')
    c = commands.add_parser('compare')
    c.add_argument('experiment')
    c.add_argument('--base', default=None,
                   help='the setting to compare with (default: %s, or default if the '
                        'experiment does not have it)' % BASELINE)
    args = parser.parse_args()
    if args.command == 'compare':
        compare(args.experiment, args.base)
    elif args.command == 'root':
        root()
    else:
        points()


if __name__ == '__main__':
    main()
