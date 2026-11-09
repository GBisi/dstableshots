# RQ0 v2: archived consensus-weight mechanism study

**Research status:** Protocol and implementation of an **exploratory, read-only** mechanism diagnostic. Frozen RQ0 v2 source observations and all 247 QPU subsets already exist. This analysis performs **no** new quantum simulation, no calibration experiments, and no ideal-dependent online weighting. **It is not independent confirmation.**

## Question

Does leave-one-out inter-QPU consensus help because it reduces the influence of individual QPUs whose noise makes their output less faithful to the ideal? When can high inter-QPU agreement instead be misleading?

RQ0 v2 found that much of the average consensus improvement is concentrated in subsets containing FakeKyoto. But that observation alone does **not** demonstrate the intended weight-suppression mechanism. To test it, study the **actual weights stored in the immutable raw RQ0 v2 observation files**.

## Data sources (no new measurements)

- 88 archived source groups under results/raw_archive/rq0e/dss-full-20261106-r0-gNNN. Each is checksum-audited and contains 178,560 policy observations = 44,460 matched 4-policy distributed scenarios + 720 singleton observations.
- All **3,912,480 distributed scenarios** at all 247 subsets, all eight circuits, 4–14 qubits, five source seeds, both allocation regimes, six total-shot ceilings and three repetitions.
- Every singleton's 100,000-shot RQ0 row gives the **full archived noisy histogram** evaluated against the *same circuit and seed's exact noiseless ideal reference*. Because RQ0 samples from 100k counts without replacement, its 100k shot count vector is the original stored histogram, not a new simulation. Three repetitions of that full-100k draw are equal by construction; use repeat zero for the fixed offline comparison.
- Compare this **offline quality reference** with target-circuit consensus weights. The reference has finite-source uncertainty (concern C unchanged). It was not available for deployed weight choice and does not count as a new calibration dataset or new probe shots.

## Definitions and interpretation

Let w_m be the archived consensus weight and e_m the archived single-backend 100k-shot TVD to the exact ideal.

- **Ideal TVD gain:** TVD(uniform merged, ideal) − TVD(consensus merged, ideal). Positive favors consensus.
- **Offline quality preference:** mean_m(e_m) − sum_m w_m e_m. Positive means consensus *happened to* weight smaller offline source errors more heavily. This is **not** the merged TVD improvement; convex mixing can cancel or amplify bias, and the TVD norm is nonlinear.
- **Rank concordance:** fraction of backend pairs with distinguishable weights and source errors for which the lower-error backend receives more weight.
- **Top-weight correctness:** when the weights and offline source errors each have a unique leader, fraction where the highest-weight device has the lowest offline source error. All tied cases are excluded from the eligible denominator and counted in the denominator metadata.
- **Effective QPU count:** 1/sum_m(w_m squared), in [1,M] for valid convex weights. It measures effective mixture diversity, **not** executing QPU count or actual saved shots.
- **Fraction downweighted:** fraction of scenarios in which w_m is below 1/M for that subset.
- **Consensus harm:** consensus ideal TVD exceeds uniform ideal TVD for the *same* subset, original circuit/seed, total budget, allocation and repetition.

All errors used for rank assessment are offline and remain prohibited as online decision inputs.

## One-command analysis and automatic GitHub publication

Execute on the DGX holding the original ignored outputs/ and/or the checked-out verified Git raw archives.

Before executing, update the clean repository to main, activate its venv, and run the focused regression tests.

~~~bash
cd /raid/g.bisicchia/dstableshots
git pull --ff-only origin main
source .venv/bin/activate

python -m pytest -q tests/test_rq0_weight_mechanism.py

mkdir -p runlogs
set -o pipefail

nice -n 10 python -u scripts/analyze_rq0_weight_mechanism.py \
  --run-id dss-full-20261106 \
  --restore-missing \
  --publish \
  2>&1 | tee runlogs/dss-full-20261106-consensus-mechanism.log
~~~

There are 88 progress messages of the form [001.14% Mechanism], ... [100.00% Mechanism]. The final audited result is automatically Git-committed and pushed to main, with the percentage as the **first commit-subject text**:

[100.00% RQ0v2 Mechanism] publish full 247-subset consensus weight diagnostic (3,912,480 scenarios)

If a locally retained shard is absent, the script restores its verified contents from the immutable results/raw_archive/rq0e/ tar archive; it checks raw-file SHA-256 against the source archive index. No new simulation happens. A missing or corrupt source archive fails closed. It never overwrites an existing published report. The script refuses partial publication (--max-groups < 88).

## Expected outputs

Under results/rq0/dss-full-20261106/consensus_mechanism/:

- REPORT.md: computed numerical analysis of effective QPU counts, quality alignment and Bayesian-looking failure cases by named backend, subset size, algorithm family and shot budget (no probabilistic Bayesian inference is claimed).
- mechanism_overall.csv: all budgets, all sizes and both shot allocations.
- mechanism_by_algorithm.csv and mechanism_by_workload.csv: algorithm and algorithm × qubit-size interactions.
- mechanism_by_exact_subset.csv: all 247 named subsets.
- mechanism_by_workload_subset.csv.gz: all named subsets × circuit families × qubit sizes × budgets and allocations, compressed.
- mechanism_by_kyoto_presence.csv: exact Kyoto-present versus Kyoto-absent contrasts by budget and subset size.
- mechanism_kyoto_by_workload.csv: original circuit-family/size clusters for Kyoto contrasts.
- mechanism_by_quality_alignment.csv: offline quality alignment versus actual measured consensus harm, all budgets and QPU subset sizes.
- consensus_weights_by_backend.csv and consensus_weights_by_backend_algorithm.csv: mean weights, fraction suppressed versus 1/M, offline source errors and quality rank extrema.
- analysis_manifest.json: source-archive hash for every shard and count checks, no new source simulation.

The analysis consumes all 88 groups with two sequential scans per archive (full-shot singleton references first, paired policy rows second) and writes only aggregated new results. Its numerical report includes exploratory 1,600-draw **algorithm-size workload-cluster bootstrap intervals** for weight-quality alignment and ideal fidelity improvement at M=4 and M=8, B=40k, equal allocation. Those intervals are not independent confirmation and are not corrected for multiple comparisons.

## Scientific caveats

1. These are *strongly dependent* subset/repeat observations over a limited set of original circuits and eight noisy fake backend models. Hundreds of thousands of rows do not create hundreds of thousands of independent logical workloads.
2. The source backend error is the stored full-100k histogram's TVD to exact ideal, **not a theoretical noiseless-distance expectation**, **not a new independent calibration**, and **not available online**.
3. Correlation between observed weights and source errors suggests, but does not prove, a mechanism. The archive does not retain full per-device histogram distributions for each sampled subset/pilot; those would be required to diagnose shared-majority bias in more detail. No new circuit execution is required, but such further diagnostics would need a reconstruction using saved original counts.
4. This study uses full-sample RQ0 weight estimates; RQ1/RQ2's pilot-frozen weights are a different deployed estimator.
5. We make **no change** to the separately frozen independent-confirmation design: DSS-HA versus VAR-HA, primary 40k equal total shots with uniform merge, all 247 subsets, fresh uninspected source circuits/noise, paired fidelity-preservation analysis.

No raw archive, original protocol, or source campaign will be rewritten by this diagnostic.
