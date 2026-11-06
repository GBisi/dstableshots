# RQ0 v2 — exhaustive 247-subset execution and verification

**CURRENT EXECUTION ENTRYPOINT:** [Unified, resumable one-command runbook](RUN_ALL_CAMPAIGNS.md) and `scripts/run_all_campaigns.py`. This automatically audits/pushes 88 individual group archives with commit subjects starting with completion percentages, and publishes a whole-campaign analysis after full coverage. The one-shot RQ0 command below is retained as a legacy/manual alternative; it does **not** implement percent-first per-shard progress commits and is not the preferred full-scale workflow.


**Scientific status:** Registered exploratory extension only, no completed v2 results yet. Historical RQ0 v1 outputs and protocol are immutable. The full study covers eight algorithms × 4–14 qubits × five source seeds × every one of 247 2–8 QPU subsets, all six total-shot budgets, two allocation modes, three synthetic replay draws and four merging policies.

## 1. Local code and fixture checks

From a restored, authenticated checkout of the current repo:

```bash
python -m pytest -q tests/test_rq0_core.py tests/test_rq0_integration.py tests/test_rq0_exhaustive.py
```

Small fixture/bounded-group runs are engineering smoke tests, not scientific observations. The script defaults to `--study v1`; select v2 explicitly.

## 2. Full QSimBench++ execution — ONLY on the host holding the restored archive

```bash
cd /raid/g.bisicchia/dstableshots
git pull --ff-only origin main
source .venv/bin/activate
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python scripts/run_rq0.py \
  --study v2 \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --run-id rq0e-v2-full-4w \
  --workers 4 --monitor-interval 2 \
  --min-subset 2 --max-subset 8 \
  --budgets 10000,20000,40000,60000,80000,100000 \
  --repeats 3 --lambda-consensus 5 --shrinkage 0.5 \
  --random-seed 20261026 --split-seed 20261026 \
  --publish
```

The source requires QSimBench++ restored `tables/runs`, `tables/counts_long` and `artifacts/runs`. **Do not run** if the published original archive is not available and checksum-verifiable. In full mode the script checks exactly **3,912,480 distributed scenarios, 63,360 singleton rows and 15,713,280 total policy observations** before publishing. Never label a partial fixture or abbreviated grid full.

## 3. Scientific artifacts and interpretation

Under `results/rq0/rq0e-v2-full-4w/` expect:

- Existing `summary.csv`, `stratified.csv`, `paired_effects.csv` covering **M=2..8**; the plotter now includes all subset sizes.
- `by_exact_subset.csv`: named combination and mean ideal TVD/target rate.
- `by_exact_subset_algorithm.csv`: named combination by algorithm.
- `by_exact_subset_qubits.csv`: named combination by qubit size.
- `by_exact_subset_workload.csv.gz`: algorithm × qubit size × named combination interactions, gzip-compressed.
- `exhaustive_coverage.json`: 247 unique subsets, 88 workload groups and full row count.
- `REPORT.md`, `manifest.json`, exact-reference diagnostic and resource profile.
- Lossless raw archive under `results/raw_archive/rq0/`, according to the existing repository publication contract.

Data processing may be more expensive than RQ0 v1. Verify memory/disk capacity before starting. A full run is not possible from an environment with only the GitHub repository files but without the restored QSimBench++ source archive. No independent new source campaign or physical-QPU observations are implied.

## 4. Existing-data QPU membership analysis (no new simulations)

```bash
python scripts/summarize_qpu_membership.py \
  --rq1e-edges results/rq1_exhaustive/rq1e-v11-six-ceilings-16w/marginal_add_one_qpu.csv \
  --rq2-exact-subsets results/rq2/rq2-exhaustive-v1/fixed_by_exact_subset.csv \
  --output-dir outputs/membership-descriptive \
  --split test --budget 40000 --merger consensus_frozen --epsilon 0.005
```

The reports are *descriptive effects of configuration changes*, not isolated causal QPU-quality estimates or deployable subset selection. Retain all original sample streams, immutable historical reports, and appropriate workload-cluster pairing for any subsequent inferential analysis.
