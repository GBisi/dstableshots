# RQ2 exhaustive analysis — reproducible local pipeline

**Input:** all 1,408 completed and independently verified `rq2-exhaustive-v1` raw
shard folders in `outputs/rq2/`; QSimBench++ pinned to commit
`90920baa018f408725bc58b1570199b163b90a06`. **Never rerun experiments.**

## Execute on the DGX

```bash
cd /raid/g.bisicchia/dstableshots
source .venv/bin/activate
git pull --ff-only origin main
python -m pytest -q tests/test_rq2_report.py
mkdir -p runlogs
set -o pipefail
/usr/bin/time -v -o runlogs/rq2-analysis.time \
  nice -n 10 python -u scripts/analyze_rq2.py \
  2>&1 | tee runlogs/rq2-analysis.log
```

Expected terminal output: `status: complete`, `groups: 88`,
`observations: 52588800`, `paired_units: 2692800`. The output is written **once**
under `results/rq2/rq2-exhaustive-v1/`; the script refuses to overwrite
existing results or touch original raw observations. An incomplete analysis
folder remains on failure; inspect and move it aside manually before retrying.
The only temporary and output files live in the repository on `/raid`; no
external DB service or GPU is needed.

The algorithm uses streaming `gzip`/CSV parsing and bounded per-cell
histograms, not a giant in-memory DataFrame. Expect CPU-intensive processing:
it consumes 52.6 million CSV rows and groups matched trials by contiguous
seed/subset/ceiling/repeat/merger with four policies and four detectors.
The repository's `audit.json` is checked for each shard; SHA-256 verification
of all archive bytes was performed separately on the DGX with
`python scripts/publish_raw.py --verify <archive-folder>`.

## Produced artifacts

- **`REPORT.md`**: primary DSS-HA matched comparisons with workload-clustered CIs.
- **`analysis_manifest.json`**: output provenance, counts, seeds, splits, grid.
- `fixed_policy_summary.csv`: A policy-level TVD, tail, target attainment.
- `fixed_paired_effects.csv`: all six predeclared signed A scheduler contrasts,
  stratified by budget, merger, QPU count and corrected RQ1 split. `all` QPU
  count is an *observation-weighted* estimate over the 247 multi-QPU subsets.
- `fixed_by_algorithm.csv`, `fixed_by_workload.csv`,
  `fixed_by_exact_subset.csv`: family/workload/membership heterogeneity.
- `stopping_frontier.csv`: B means, medians, p95 TVD and shots, rate of early
  stops, target attainment, and mean fraction of shot ceiling saved.
- `stopping_vs_fixed.csv`: same-policy B-minus-A matched TVD and shots at each
  detector setting, with workload-clustered intervals. Negative TVD delta
  means B improved; negative shot delta means B saved shots.
- `workload_splits.csv`, `corrected_split_labels.csv`: RQ1 validation/test
  labels reconstructed with RQ1 split seed `20261026` rather than the RQ2
  replay seed `20261029`. **The raw CSV labels are deliberately unchanged.**

## Scientific constraints

- Experiment A compares policies at *identical total executed shot budgets*.
  Signed differences are `ideal_tvd(lhs) - ideal_tvd(rhs)`; less is better.
- Experiment B detector settings are analyzed separately, and are paired
  **within policy** against the fixed-shot result on the same synthetic stream.
  Comparisons *across* B policies have potentially different realized shot
  counts; `stopping_frontier.csv` should be interpreted as a fidelity–cost
  frontier, not a matched-shot policy ranking.
- Uncertainty resamples algorithm/qubit-size workloads (88 clusters). Each
  bootstrap draw reweights the full original paired workload observations;
  intervals are 95% percentile, unadjusted for multiple comparisons. All
  workloads have equal numbers of units in each full-design subgroup, but
  the code also supports unequal cell counts.
- Two-QPU consensus and uniform merger results are mathematically identical;
  their duplicate rows remain separate **merger strata** and should not be
  pooled as independent replications. Singleton controls have policy `single`
  and are excluded from scheduler contrasts.
- Median and p95 TVD and signed-tail statistics are computed using streaming
  bins with step `0.0001`; median/p95 shot counts are exact on the 50-shot
  lattice. Mean TVD and paired mean differences retain raw floating-point
  precision. No storage or inference for true live shot order or drift.
- The v1 protocol is exploratory due to prior RQ0/RQ1 data exploration.
  Do not interpret unadjusted post-hoc subgroup CIs as confirmatory evidence.

## Validate before publishing

```bash
cat results/rq2/rq2-exhaustive-v1/analysis_manifest.json
sed -n '1,100p' results/rq2/rq2-exhaustive-v1/REPORT.md
head -n 3 results/rq2/rq2-exhaustive-v1/fixed_paired_effects.csv
head -n 3 results/rq2/rq2-exhaustive-v1/stopping_frontier.csv
```

After manual scientific review of sign, group heterogeneity, sample counts,
and tail risk, version and publish the **compact** analysis results directly
to GitHub `main` without a PR or GitHub Actions. Do not commit `outputs/`,
large temporary files, or rerun the original RQ2 source data.

For development-only partial runs, use a **fresh output path** plus
`--group-start 0 --group-stop 1 --subset-stop 16 --allow-partial --bootstrap 0`.
Such output is explicitly labeled `partial` and must not be mistaken for the
exhaustive analysis.
