# RQ1-E full six-ceiling DGX execution

**Frozen design:** [RQ1-E v1.1 protocol](../protocols/RQ1_exhaustive_subsets_v1_1.md). This is a post-hoc exploratory extension of original RQ1. The prior 3-budget/4-worker example is superseded.

## Preflight in DGX

```bash
cd /raid/g.bisicchia/dstableshots
git pull --ff-only
source .venv/bin/activate
python -m compileall -q src scripts tests
python -m pytest -q tests/test_rq1_exhaustive.py tests/test_rq1_exhaustive_pubgate.py tests/test_rq1_publish.py tests/test_git_publication_contract.py
git status -sb
df -h / /raid
df -BG . | tail -n 1
test ! -e outputs/rq1_exhaustive/rq1e-v11-six-ceilings-16w
test ! -e results/rq1_exhaustive/rq1e-v11-six-ceilings-16w
```

The two `test ! -e` commands should exit successfully (status 0); if one fails, stop and select a fresh run ID. Do not run if tests fail, tracked files are dirty, shared host capacity is inadequate, or fewer than 25 GiB are free on the project filesystem. The original DGX banner reported 94.6% root disk use; monitor actively.

## Start tmux and run

```bash
tmux new -s rq1e-six-full
```

In the tmux pane:

```bash
cd /raid/g.bisicchia/dstableshots
source .venv/bin/activate
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
mkdir -p runlogs
set -o pipefail

nice -n 10 python -u scripts/run_rq1.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --subset-mode exhaustive \
  --max-subset-size 8 \
  --run-id rq1e-v11-six-ceilings-16w \
  --workers 16 \
  --monitor-interval 2 \
  --budgets 10000,20000,40000,60000,80000,100000 \
  --repeats 3 \
  --epsilons 0.005,0.01 \
  --publish \
  2>&1 | tee runlogs/rq1e-v11-six-ceilings-16w.log
```

Detach using Ctrl+B, then D.

## Check progress in another SSH terminal

```bash
tail -n 20 /raid/g.bisicchia/dstableshots/runlogs/rq1e-v11-six-ceilings-16w.log
df -h / /raid
pgrep -af 'scripts/run_rq1.py'
```

Expected: 88 groups, **31,553,280 policy rows**. The runner computes compact summaries, measures CPU/RAM and attempts a guarded automatic Git commit/push of results. Raw observations remain under `outputs/rq1_exhaustive/rq1e-v11-six-ceilings-16w/observations.csv.gz`. Compact published reports appear in `results/rq1_exhaustive/rq1e-v11-six-ceilings-16w/`.

The safe shared Git publisher retries non-fast-forward rejections without force-pushing. It cannot resolve authentication failures, conflicts, or repeated concurrent updates. Completed local observations are preserved if publication fails. Do not rerun a completed experiment just because Git push fails.

The 100k ceiling uses **synthetic iid replay from an archived 100k-shot histogram**, not new hardware observations; beware diminishing new statistical information from the archived source.
