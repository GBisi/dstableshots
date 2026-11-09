# Paper evidence gaps G1, G3, G4 — DGX execution and interpretation

**Status:** code committed, **DGX validation/execution pending**.
**Protocol:** [PAPER_GAPS_1_3_4_v1](../protocols/PAPER_GAPS_1_3_4_v1.md).

This is read-only scientific analysis using the existing previously inspected
QSimBench++ archive. Do **NOT** present as new independent confirmation.
Do **NOT** modify immutable RQ0/RQ1/RQ1-E/RQ2 rows. The runner creates
distinct, resumable local group files under ignored outputs/ and publishes
only compact completed CSV/REPORT/manifest via the established shared
git_publish helper.

## Important methodological controls

- **G1** evaluation: 67 corrected-split test algorithm-size workloads;
  21 validation workloads are used only to train prior single-QPU
  selection. Group seeds 0..4, 3 IID replays, all 70 size-4 subsets and
  the all-eight subset, B=40,000 shared total shots. For each merger,
  compare fixed distributed against validation-global, validation-family,
  pilot-medoid and per-trial oracle-best single. All four single
  strategies receive the same total B, but **prior-trained selectors
  use past ideal labels and their original training costs are excluded**.
  The target-circuit pilot-medoid uses 200 counted shots per member QPU,
  so the selected device receives B-(M-1)*200 estimator shots.
  The hindsight oracle is **not deployable**. The full run cross-checks
  exact fixed distributed means against original immutable RQ1-E F
  summaries on the test split (M=4 and 8, both mergers); any discrepancy
  aborts publication.
- **G3**: 16 preselected source workloads (sizes 4 and 14 for each of
  eight algorithm families), all five original seeds, deterministic
  one 4-QPU subset and the all-eight subset, 32 outer 100k-source
  multinomial bootstrap draws × 3 inner synthetic replay draws.
  Compare **RQ0 full-sample** consensus and uniform on the same fixed-B
  empirical counts. Preserve zero empirical support; this bootstrap
  does NOT capture unobserved outcomes, noise drift or misspecification.
  Source bootstrap and shot replay are paired within each candidate
  merger; the 100k source archive is not new quantum data.
- **G4**: all 88 groups, five seeds, three iid replays, 4 deterministically
  ranked subsets each of M=2 and M=4 plus the all-eight subset;
  compare original 50*M-shot G checkpoints to 200-TOTAL-shot G checkpoints
  on identical RQ1-E streams/pilot weights, with B=40k,
  epsilon=.005, lookback 3 and patience 3. M=4 outcomes **must exactly
  agree**, including stop shots, estimator and device ledger.
  Compare signed TVD and shots, against the same fixed-B baseline;
  report early-stopped-only relative-fidelity failures and tails.

These are **three distinct estimands**; do not combine across RQ0/RQ1
weight policies as if identical. Rank by practical effect magnitude, not
by statistically nonzero tiny values or the number of replay rows.
Use exploratory 95% CIs resampled by algorithm-size workload clusters
and report sign, adverse p95 and per-family exceptions.

## Preflight (DGX)

~~~bash
cd /raid/g.bisicchia/dstableshots
git pull --ff-only origin main
source .venv/bin/activate

python -m compileall -q src scripts tests
python -m pytest -q \
  tests/test_paper_gaps.py \
  tests/test_rq1_exhaustive.py \
  tests/test_rq2_core.py \
  tests/test_git_publication_contract.py

git status -sb
df -h / /raid
df -i / /raid
~~~

Do not proceed if a test fails, the tracked worktree is dirty, or the
source dataset is missing. This shared DGX has previously had serious
root-filesystem pressure; monitor / even though main data are on /raid.

~~~bash
cd /raid/g.bisicchia/dstableshots
mkdir -p scratch/paper-gaps-tmp runlogs
export TMPDIR="$PWD/scratch/paper-gaps-tmp"
export XDG_CACHE_HOME="$PWD/scratch/paper-gaps-cache"
export OMP_NUM_THREADS=1
export OPENBLAS_NUM_THREADS=1
export MKL_NUM_THREADS=1
export NUMEXPR_NUM_THREADS=1
~~~

## Gate A — One-group integration (no automatic publishing)

G1: first corrected test workload is ae/5, group 001.
The runner still trains selection scores on the corrected validation groups.

~~~bash
nice -n 10 python -u scripts/run_paper_gaps.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --mode g1 --group-start 1 --group-stop 2 \
  --run-id paper-g1-ae5-smoke-v1 --workers 1 \
  2>&1 | tee runlogs/paper-g1-ae5-smoke-v1.log
~~~

Expected G1: **2,130 rows** (5 seeds × 3 repeats × 71 subsets × 2 mergers).

G3: ae/4, group 000. Source multinomial bootstrap is deliberately bounded.

~~~bash
nice -n 10 python -u scripts/run_paper_gaps.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --mode g3 --group-start 0 --group-stop 1 \
  --run-id paper-g3-ae4-smoke-v1 --workers 1 \
  2>&1 | tee runlogs/paper-g3-ae4-smoke-v1.log
~~~

Expected G3: **960 paired rows** (five seeds × 32 outer × 3 inner
× two chosen subset sizes).

G4: ae/4, group 000. This is the exact-identity regression guard for M=4.

~~~bash
nice -n 10 python -u scripts/run_paper_gaps.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --mode g4 --group-start 0 --group-stop 1 \
  --run-id paper-g4-ae4-smoke-v1 --workers 1 \
  2>&1 | tee runlogs/paper-g4-ae4-smoke-v1.log
~~~

Expected G4: **270 paired rows** (5 seeds × 3 repeats × 9 subset
combinations × 2 mergers). Every four-QPU pair must agree exactly.

## Full analyses after all three gates succeed

**Run sequentially**, not concurrently; use tmux for each and inspect
resource telemetry from the smoke group before selecting worker count.
Default 4 workers is conservative, not benchmark-optimized for these
different analysis kernels. In a tmux session, run:

G1 — primary decisive single-device competitiveness:

~~~bash
cd /raid/g.bisicchia/dstableshots
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
export TMPDIR="$PWD/scratch/paper-gaps-tmp"
mkdir -p "$TMPDIR" runlogs
set -o pipefail
nice -n 10 python -u scripts/run_paper_gaps.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --mode g1 --run-id paper-g1-single-competitiveness-v1 \
  --workers 4 --publish \
  2>&1 | tee runlogs/paper-g1-single-competitiveness-v1.log
~~~

Expected **142,710 paired rows** across 67 corrected test
algorithm-size workloads. Checks original RQ1-E F mean exactly
before publication.

G4 — controlled 200-shot detector clock:

~~~bash
nice -n 10 python -u scripts/run_paper_gaps.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --mode g4 --run-id paper-g4-200shot-global-clock-v1 \
  --workers 4 --publish \
  2>&1 | tee runlogs/paper-g4-200shot-global-clock-v1.log
~~~

Expected **23,760 paired rows**, 88 workload groups.

G3 — finite archived histogram source sensitivity (potentially
more expensive due to 100k-count vector bootstrap at large support):

~~~bash
nice -n 10 python -u scripts/run_paper_gaps.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --mode g3 --run-id paper-g3-source-uncertainty-v1 \
  --workers 4 --publish \
  2>&1 | tee runlogs/paper-g3-source-uncertainty-v1.log
~~~

Expected **15,360 paired rows**, 16 selected algorithm-size groups.
The source-bootstrap CI resamples both algorithm-size workloads and
outer source-histogram perturbations; this does not remove bias due to
unseen support or simulator drift.

## Recovery and final outputs

Local work files: outputs/paper_validation/<run-id>/groups/*.csv.gz and
per-group JSON files with SHA-256 checksums. A rerun with unchanged ID,
code, parameters and dataset reuses completed groups. A .active.lock is
a safeguard against duplicate processes; **verify no process is running**
before deleting an orphan lock.

Final compact GitHub outputs:

- results/paper_validation/paper-g1-single-competitiveness-v1/
  - REPORT.md, analysis_manifest.json, single_vs_distributed.csv,
    absolute_ideal_tvd.csv, by_algorithm.csv, selected_device_counts.csv
- results/paper_validation/paper-g4-200shot-global-clock-v1/
  - REPORT.md, analysis_manifest.json, clock_sensitivity.csv, by_algorithm.csv
- results/paper_validation/paper-g3-source-uncertainty-v1/
  - REPORT.md, analysis_manifest.json, source_bootstrap.csv

The paper should prefer the **corrected test** slice for G1 and must
identify prior-ideal device selection as trained with archive labels and
excluded historical training cost. G4 estimates relative effects of the
detector-clock change on the SAME trial. G3 is a plug-in finite-source
sensitivity check, not a physical uncertainty guarantee.

If any report is surprising, inspect per-workload effects and missing
support before declaring a general advantage for distribution.
