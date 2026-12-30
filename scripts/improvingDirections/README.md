# Experiments on improving directions

These experiments test three changes to how MibS uses improving directions in
intersection cuts (IDICs): a faster local search, a better choice among the directions
found at a point, and a pool that reuses directions. They run with
[coinbench](https://github.com/coin-or-tools/coinbench) on the machine where you start
them. They follow the experiments of
[the ID paper](https://arxiv.org/abs/2511.03566), rerun on MibS 1.3.

| Parameter | Meaning | Default |
|---|---|---|
| `MibS_localSearchType` | 0: test all short directions; 1: build them by repairing violated constraints | 0 |
| `MibS_improvingDirectionChoice` | 0: the sparsest direction; 1: the one that blocks the fewest rays; 2: a random one (a baseline for experiments) | 0 |
| `MibS_useImprovingDirectionPool` | 1: try the directions that gave cuts before, and search only if none is feasible | 0 |
| `MibS_maxImprovingDirectionPoolSize` | size of the pool | 50 |
| `MibS_improvingDirectionPoolDepthUb` | only directions found down to this depth enter the pool; -1: all | -1 |
| `MibS_logImprovingDirectionFreq` | n: compare the cuts of all candidates at every n-th point; 0: off | 0 |

With the defaults, MibS takes the same decisions as without these changes.

## 1. Set up the machine

Build MibS with [coinbrew](https://coin-or.github.io/coinbrew):

```
wget https://raw.githubusercontent.com/coin-or/coinbrew/master/coinbrew
chmod u+x coinbrew
./coinbrew fetch --main-proj https://github.com/febattista/MibS \
    --main-proj-version improving-directions-1.3-ideas --no-prompt
./coinbrew build MibS -b build -p "$PWD/dist" --tests none -j 8 --no-prompt
```

The branch cannot be given as `MibS@improving-directions-1.3-ideas`: because of the dot,
coinbrew would look for a `stable` branch.

On macOS, add `CC=gcc-12 CXX=g++-12` (from Homebrew) to the build command, since some
dependencies do not compile with Apple's compiler. If the build stops with "Build failed"
right after it installs a project, repeat the command: it continues from there.

Get the instances, which are only in the branch of the ID paper:

```
git clone --depth 1 --filter=blob:none --sparse --branch improving-directions \
    https://github.com/febattista/MibS id-data
git -C id-data sparse-checkout set data/improvingDirectionDatasets
```

Install coinbench (Python 3.10 or later):

```
python3 -m venv venv
source venv/bin/activate
git clone https://github.com/coin-or-tools/coinbench
pip install ./coinbench
```

Set the paths. All commands below need them:

```
export ID_MIBS=$PWD/dist/bin/mibs
export ID_DATA=$PWD/id-data/data/improvingDirectionDatasets
export ID_OUT=$PWD/results
cd MibS/scripts/improvingDirections
```

Write the instances in five random orders of rows and columns, to `$ID_DATA-orders` (36 MB):

```
python permute.py
```

## 2. Try it

Four instances with every Stage 2 setting and a limit of 10 seconds, in a directory of
their own:

```
ID_TIME=10 ID_OUT=/tmp/id-test coinbench run stage2_iblp.py --jobs 4 --limit 56
ID_OUT=/tmp/id-test python analyze.py compare stage2_iblp
```

Do not use a limit of 3 seconds or less: MibS stops solving subproblems 3 seconds before
the limit, and then it only prints its log.

## 3. Run the experiments

```
coinbench run stage1_points.py --jobs 8
coinbench run stage1_root.py --jobs 8
coinbench run stage2_iblp.py --jobs 8
coinbench run stage2_interd.py --jobs 8
```

`BEST` in `stage3_iblp.py` and `stage3_interd.py` is the setting proposed as the default after
Stage 2. Run Stage 3 with

```
coinbench run stage3_iblp.py --jobs 8
coinbench run stage3_interd.py --jobs 8
```

| Experiment | Settings | Instances | Runs | CPU-hours |
|---|---|---|---|---|
| `stage1_points` | today's search | all 676 | 676 | at most 23 |
| `stage1_root` | 3 choices | 277 IBLPs | 831 | at most 138 |
| `stage2_iblp` | 14 | 167 solved IBLPs, 5 orders | 11690 | 409 |
| `stage2_interd`, `stage2_interd04` | 5, 1 | 374 solved interdiction, 5 orders | 11220 | 736 |
| `stage3_iblp` | 3 | the same IBLPs, and the other 110 once | 2835 | 415 |
| `stage3_interd` | 3 | as in Stage 2 | 5610 | 232 |

The CPU-hours of Stage 2 are measured, and those of Stage 3 are estimates from the run times of
the ID paper. `stage2_iblp_repair` runs only the last two settings of `stage2_iblp`. The solved
instances are those that at least one setting solved there (`lists/`).

- **Jobs:** use at most one job per physical core, and leave the machine alone meanwhile,
  since the decision is based on times. Each run may use up to 16 GB, so check that the
  machine has enough memory for all jobs.
- **Interruptions:** running the same command again continues with the missing runs. A run
  that was interrupted has an output file, so add `--rerun-failed` to repeat it.
- **Partial results:** every instance runs once before any runs in a second order, so the
  analysis is meaningful at any time.
- **Limits:** 3600 seconds, checked by MibS, and coinbench kills a run 300 seconds later. The
  memory limit works only on Linux.

## 4. Look at the results

```
python analyze.py points
python analyze.py root
python analyze.py compare stage2_iblp
```

`compare` works for all experiments of Stages 2 and 3. `ID_OUT` can be copied to another
machine and analyzed there. To check the answers against the optimal values of the ID paper:

```
coinbench check $(for s in $ID_OUT/stage2_iblp/mibs/*; do echo $(basename $s)=$s; done) \
    --solu lists/known.solu
```

`coinbench profile` takes the same arguments and draws performance profiles.

- **Time ratio:** the ratio of the shifted geometric means of the CPU times (shift 1 second),
  with unsolved runs at the time limit. Each instance counts once, with the mean over its
  orders.
- **Interval:** a 95% bootstrap interval over the instances.
- **Lost:** instances that the baseline solves in at least half of their orders and the other
  setting does not.
- **Better:** the whole interval is below 1 and no instance is lost. This is the condition to
  change a default.

## Things to keep in mind

- The rows of `SETTINGS` in `idCommon.py` are those of the note.
- Stage 2 ran on a build (326cae0) that differs from the current one in two points. The search
  in the pool stopped after 10 feasible directions, and now it checks all. An intersection cut
  whose coefficients are all below the tolerance stopped MibS with the error "length = 0", and
  now it is discarded.
- On pure integer IBLPs, the default of MibS 1.3 already generates IDICs, from the directions
  that the MILP finds. So `default` in `stage3_iblp` corresponds to "MibS IDIC-MILP" in the ID
  paper, not to "MibS (default)".
- On interdiction problems, `stage2_interd` sets `MibS_milpCutStrategy` to 1, as in the ID
  paper. The default of 1.3 is different.
- The depth of a cut is measured after the coefficients of integer nonbasic variables are
  lowered to 1, i.e., on the cut that MibS adds.
- Part of these instances was used to design the changes. Before changing a default, repeat
  Stage 3 on other instances, e.g., from [BOBILib](https://bobilib.org): set `ID_NEW` to their
  directory (one `.mps` and one `.aux` file per instance) and run `stage3_new.py`.
