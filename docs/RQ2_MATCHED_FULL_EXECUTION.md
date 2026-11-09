# RQ2-B complete matched-executed-shot analysis: all workloads and QPU subsets

**Status:** full-universe read-only scorer and reporter implemented, **DGX execution pending**.
Research question: at each stopped scheduler's own actual shot count N, how does
its ideal-reference TVD compare to static-uniform scheduling at that **same N**?

The original 52,588,800 RQ2 v1 observations are complete and immutable.
This is an exploratory secondary analysis of the original archived streams,
**not a new scheduler experiment** and **not independent confirmation**.
Unlike Experiment A (fixed B, same shots for direct DSS_HA/VAR_HA contrasts),
Experiment B stops at policy-specific N and therefore cannot establish direct
DSS-versus-VAR superiority from differences of mean signed deltas.

## Planned primary setting

- Original full RQ2 v1, 88 workload groups; 5 circuit seeds; 3 synthetic IID
  repetitions; all 247 distributed QPU subsets (2 through 8); both fixed
  mergers and all 4 schedulers.
- Original ceiling B=40,000, stopping epsilon 0.005, patience 3.
  Original global detector uses 200 **total** shot checkpoints.
- Expected **29,640 reconstructed stopping rows per workload**, total
  **2,608,320 matched-shot rows**, including **652,080 direct
  static-uniform self-checks**. Singletons are excluded because allocation
  is not a meaningful comparison for them.
- Original eight-backend source streams regenerated from their exact
  immutable SHA-256 seed keys. The only reconstructed policy is
  static_uniform at the actual N, with the original 200 counted pilot shots
  per QPU and weights frozen from pilots.
- Full algorithm-size cluster bootstrap, size/membership/family breakdown,
  95th percentile signed degradation, 1% and 5% tolerance among all and
  early-stop-only trials. Original 29 incorrect raw validation/test labels
  corrected with the RQ1 split seed 20261026.

## Reproducibility and safeguards

- Each original RQ2 source shard is required to have a completed manifest,
  verified structural audit and the frozen full-grid settings. Every source
  subgroup must match original algorithm, size and hash seed.
- If the original static_uniform result differs from the reconstructed
  static-uniform prefix by more than 5e-10 TVD, **abort**.
- If original frozen merger weights differ from re-derived pilot weights
  by more than 1e-12 (absolute), **abort**.
- Every source algorithm-size group must have all 247 distributed subsets,
  all five seeds, three repetitions, both mergers and four policies
  (29,640 rows). Each group writes an atomic hashed local result.
- Do not use noisy backend histograms, exact noiseless probabilities,
  or global stop times to choose new schedules. Exact ideals are used for
  offline scoring only.
- Restart the same run ID after an interruption to reuse completed verified
  group files. An active/stale lock blocks concurrent duplicate jobs.
  **Check no instance is running before handling a stale lock.**
- Full publication publishes only compact summaries to GitHub via the
  shared guarded git_publish helper. Detailed scored comparisons remain in
  ignored output directories on /raid. Never push the 2.6m-row file blindly.
- No new GitHub Actions or PR workflow.

## DGX preflight

~~~bash
cd /raid/g.bisicchia/dstableshots
git pull --ff-only origin main
source .venv/bin/activate
python -m compileall -q src scripts tests
python -m pytest -q \
  tests/test_rq2_matched_full.py \
  tests/test_rq2_matched_cost.py \
  tests/test_rq2_core.py \
  tests/test_rq1_publish.py \
  tests/test_git_publication_contract.py
git status -sb
df -h / /raid
ls outputs/rq2/rq2-exhaustive-v1-g000-s000-016/audit.json
~~~

The original eight-QPU full source archive is required locally at
/raid/g.bisicchia/dstableshots/outputs/rq2, with 1,408 completed audited
shards. The GitHub compact RQ2 report alone is NOT sufficient to reconstruct
individual stopped policies at matching actual costs without these raw shards.

## One-group integration / throughput smoke

~~~bash
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
export TMPDIR=/raid/g.bisicchia/dstableshots/scratch/rq2b-tmp
mkdir -p "$TMPDIR" runlogs

nice -n 10 python -u scripts/run_rq2_matched_campaign.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --source-root outputs/rq2 \
  --campaign rq2-exhaustive-v1 \
  --run-id rq2b-equalshots-group0-smoke-v1 \
  --group-start 0 --group-stop 1 \
  --budget 40000 --epsilon 0.005 --patience 3 \
  --workers 1 \
  2>&1 | tee runlogs/rq2b-equalshots-group0-smoke-v1.log
~~~

Expected 29,640 scored rows and 7,410 validated static-uniform rows
for the ae/4 workload. Analysis manifest status **partial** (one workload,
not scientifically generalizable). No auto-push.

## Full 88-group analysis after successful smoke

Start a detached tmux session to avoid SSH disconnects:

~~~bash
tmux new -s rq2b-equalshots
~~~

Within tmux:

~~~bash
cd /raid/g.bisicchia/dstableshots
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export TMPDIR=/raid/g.bisicchia/dstableshots/scratch/rq2b-tmp
mkdir -p "$TMPDIR" runlogs
set -o pipefail

nice -n 10 python -u scripts/run_rq2_matched_campaign.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --source-root outputs/rq2 \
  --campaign rq2-exhaustive-v1 \
  --run-id rq2b-equalshots-full-40k-e005-p3-v1 \
  --group-start 0 --group-stop 88 \
  --budget 40000 --epsilon 0.005 --patience 3 \
  --workers 4 --bootstrap 1200 \
  --publish \
  2>&1 | tee runlogs/rq2b-equalshots-full-40k-e005-p3-v1.log
~~~

4 workers is a conservative start, not a performance-optimized setting.
The RQ1-E parallelism benchmark is not sufficient to establish RQ2-B's
optimal worker count. Inspect smoke CPU/RAM, shared-server load and root/raid
free space before increasing concurrency.

Progress from another SSH terminal:

~~~bash
tail -n 20 runlogs/rq2b-equalshots-full-40k-e005-p3-v1.log
df -h / /raid
pgrep -af 'run_rq2_matched_campaign.py'
~~~

All detailed output and original source data stay under ignored output paths:

- outputs/rq2_matched_cost_full/<run-id>/groups/g000.csv.gz ... g087.csv.gz
- outputs/rq2_matched_cost_full/<run-id>/groups/g000.json ... g087.json
- outputs/rq2_matched_cost_full/<run-id>/resource_summary.json and resource_timeseries.csv

The compact publishable analysis is:

- results/rq2_matched_cost/<run-id>/analysis_manifest.json
- results/rq2_matched_cost/<run-id>/REPORT.md
- results/rq2_matched_cost/<run-id>/by_subset_size.csv
- results/rq2_matched_cost/<run-id>/by_algorithm.csv
- results/rq2_matched_cost/<run-id>/by_exact_subset.csv
- results/rq2_matched_cost/<run-id>/by_workload.csv
- results/rq2_matched_cost/<run-id>/workload_splits.csv

The stored-group resumes are idempotent and hash-audited. If a group
fails during scoring, the incomplete .tmp compressed file is ignored
and re-created on the next valid invocation. If a publication push fails
due to concurrent Git updates, the safe publisher preserves the local
analysis commit and attempts one guarded non-force rebase/push.

**Interpretation:** Report policy-specific matched-cost effect and tails,
not a direct pairwise equal-N DSS_HA-vs-VAR_HA claim. The latter remains
RQ2 Experiment A's primary fixed-shot result; truly independent validation
requires fresh circuits/noise rather than reusing this inspected archive.
