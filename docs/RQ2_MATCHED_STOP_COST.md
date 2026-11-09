# RQ2 B: post-hoc matched-executed-shot allocation comparison

**Status:** implemented, **not run on DGX** as of 2026-11-09. Scientific interpretation is exploratory.

The completed [RQ2 v1](../protocols/RQ2_v1.md) experiment contains 52,588,800 policy-result rows and already answers **A: fixed-shot allocation** at exactly matched B. Its B global-stop comparisons have different realized shot counts, so they cannot isolate the effect of allocation at equal cost. These completed RQ2 results and audited raw archives must remain immutable.

The new read-only scorer [analyze_rq2_matched_stop_cost.py](../scripts/analyze_rq2_matched_stop_cost.py) reconstructs an offline static-uniform **prefix at each stopped policy's exact N shots**, using only the original per-backend synthetic stream seed and pilot-frozen merge weights. It never reruns DSS_HA, VAR_HA, static_pilot, or the stopping detector. The noiseless exact reference is used *after* allocation solely for offline evaluation.

For each B row and exactly matched N, report:
- Delta(N) = TVD(P_policy(N), P_ideal) - TVD(P_uniform(N), P_ideal).
- Per-trial relative tolerance at 1% and 5% of TVD(P_uniform(N),P_ideal); if baseline error is zero, only non-worsening passes.
- Cost N, stopping status, merger, subset, family, seed and circuit size.

**Critical safeguards:** the original *static_uniform* B rows must exactly agree with reconstructed prefixes (tolerance 5e-10 TVD), and every original frozen merger weight must match the reconstruction (tolerance 1e-12). A mismatch aborts the analysis. Original RQ2 stored split labels contain a documented bug: 29 workload labels differ from RQ1's split seed. This scorer uses the corrected SHA-256 split seed 20261026 and never overwrites the raw source labels.

This is **not** an independent data confirmation, and it is not a direct DSS_HA-vs-VAR_HA same-N head-to-head: each policy may stop at a different N. The proper direct allocation comparison is still RQ2 Experiment A. Comparing each B policy to U at *its own* N is a policy-specific cost-adjusted diagnostic; differences of these diagnostics across policies need cautious interpretation.

## DGX preflight

~~~bash
cd /raid/g.bisicchia/dstableshots
git pull --ff-only
source .venv/bin/activate
python -m compileall -q src scripts tests
python -m pytest -q tests/test_rq2_matched_cost.py tests/test_rq2_core.py
df -h / /raid
~~~

## First bounded read-only analysis

These commands use the archived completed RQ2 shard 0, subset range 240–255. They do not launch any quantum replay job or auto-publish to GitHub. The source tables are read to reconstruct original deterministic *static-uniform* prefixes.

~~~bash
python -u scripts/analyze_rq2_matched_stop_cost.py \
  --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
  --source-root outputs/rq2 \
  --campaign rq2-exhaustive-v1 \
  --group-index 0 --subset-start 240 --subset-end 255 \
  --budget 40000 --epsilon 0.005 --patience 3 \
  --run-id rq2b-matchedcost-smoke-g000-s240-255
~~~

Outputs (ignored by Git):

- \`outputs/rq2_matched_cost/<run-id>/paired_matched_shots.csv\`: signed equal-shot contrasts by trial, not aggregated significance claims.
- \`outputs/rq2_matched_cost/<run-id>/manifest.json\`: original audited shard, source archive, settings and success status.

For larger inference, run additional immutable shards and report workload-cluster uncertainty. The 88 algorithm–qubit-size workloads, not the many correlated subsets or replay repetitions, are the resampling units. Do not publish overall p-values or claim a frontier improvement based on a single shard.

**Reproducibility:** Original stream seed is pulled from each audited RQ2 shard manifest, not assumed or silently changed. Original 200-shot target-circuit pilots remain counted. No new scheduled experiment or rerun of the 52.6M-row RQ2 design is required.
