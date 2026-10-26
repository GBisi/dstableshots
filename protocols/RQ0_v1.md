# RQ0: Calibration-Free Distributed Merging (registered protocol v1)

**Registered:** 2026-10-26. **Status:** experimental protocol and code available; QSimBench++ campaign has NOT been executed here.

This document supersedes the oracle-mixture version of RQ0 in the original RESEARCH_PROTOCOL.md v0.1. RQ1 and RQ2 remain future studies. The goal is **ideal-output fidelity versus total shot count**; no latency, queues, money, or external calibration circuits.

## RQ0 and hypotheses

**RQ0:** How do deployable, target-circuit-only aggregation policies affect closeness to the ideal circuit distribution for equal and unequal splits of a fixed total number of shots across heterogeneous noisy QPUs?

- H0a (identity): with equal per-device shot counts, uniform averaging and raw count pooling yield the same result.
- H0b (empirical): leave-one-out TVD consensus may improve ideal fidelity in some QPU groups, but can be harmful when the majority shares systematic bias.
- H0c (empirical): shrinkage toward uniform merging may limit some adverse consensus effects while reducing gains elsewhere.
- H0d (identity): on subsets of exactly two QPUs, leave-one-out TVD gives identical disagreement scores, so both consensus policies return uniform weights.

No universal superiority is presupposed. A deployable algorithm must never access the test circuit's ideal result or an oracle selection of weights.

## Dataset and experiment population

Source: GBisi/qsimbenchplusplus, archived mqt_4_14_cpu snapshot commit 90920baa018f408725bc58b1570199b163b90a06. Eight noisy IBM fake-backend noise models; eight circuit families; 11 sizes (4–14 qubits); five execution seeds; 100,000 recorded shots per run. The existing data are **aggregate counts, not chronological shot streams**, and correspond to noisy simulations, not physical QPUs.

For every algorithm / size / seed, enumerate ALL QPU subsets of sizes 2, 3 and 4. With eight noisy backends, there are 28 + 56 + 70 = **154 subsets** per workload. Also evaluate each of the eight individual devices at the same *total* shot budget without ideal-informed device selection.

Across seeds, transpilation can differ. Verify saved original circuit equivalence for each compared logical workload. A difference in serialized originals triggers an exact noiseless output-probability comparison; nonmatching circuits must not be aggregated.

## References

**Primary**: exact ideal measured-bitstring probabilities reconstructed from each saved original circuit, using a statevector with the correct mapping of qubits to classical measurement bits. Unsupported mid-circuit measurement patterns cause an explicit error rather than an invented reference.

**Secondary**: sum the five 100k-shot ideal-simulator histograms into a 500k empirical ideal reference **only when their exact per-seed output distributions agree within TVD 1e-8**. Otherwise omit pooled-reference metrics. Report TVD between pooled and exact ideal. Five seeds give 500k, not 1,000k shots; finite reference error can be substantial for broad high-qubit distributions.

Reference data are never an input to the deployable merge policies.

## Aggregation policies

For QPU m with observed count vector c_m, total n_m>0 and empirical P_m=c_m/n_m, M selected QPUs, and total B=sum_m n_m:

- **A: uniform** — alpha_m = 1/M.
- **B: shot-proportional pooling** — alpha_m = n_m/B.
- **C: leave-one-out TVD consensus** — define Q_m = sum of P_j over j!=m divided by M-1; d_m=TVD(P_m,Q_m); alpha_m=exp(-lambda*d_m)/sum_j exp(-lambda*d_j). Prespecified lambda=5.0.
- **C-R: robust consensus** — alpha_m=(1-rho)/M + rho*alpha_m(C). Prespecified rho=0.5.

Merge distribution for each policy is sum_m alpha_m P_m. All weights use the **same target-circuit measurements** that count toward the shot budget, without calibration circuits, target ideal information or oracle weights. Lambda and rho are fixed exploratory choices rather than post-test tuned optima.

A and B coincide under exactly equal per-QPU allocations. C and C-R coincide with A for two-QPU subsets. These are expected identities, not scientific successes.

## Design factors

- **Total shots B**: 2,000, 10,000, 40,000 across all QPUs together, not B per QPU.
- **Allocation**: (i) as equal as possible; (ii) deliberately unequal by assigning ratios (1,2,...,M), seeded and randomly permuted across named QPUs independently of their observed quality and ideal result.
- **Replicates**: three separately seeded synthetic draws per workload/subset/allocation/budget cell.
- **Shot generation**: sample from stored 100k aggregate counts using multivariate hypergeometric draws, without replacement within each replicate. This is *conditional, synthetic sample-order proxy*, not chronological QPU replay or new hardware measurement.
- **Paired comparison**: all four merge policies receive exactly the same sampled counts in a cell.
- **Split**: SHA-256 hash of (20261026, algorithm, circuit size) modulo five; bucket zero is validation, remaining buckets are test. All seeds and subsets for one algorithm-size share one split. No test-leakage tuning.

Rough planned size: 440 algorithm-size-seed workloads, 154 subsets, 2 allocation regimes, 3 budgets, 3 replicates. Counts from one high-shot run cannot be interpreted as 3 independent physical executions.

## Metrics and analyses

**Primary analysis:** mean TVD to the *exact* ideal reference versus total shots, stratified by allocation type and subset size, evaluated on held-out test groups.

**Secondary:** median and p95 TVD; fraction with TVD<=0.05; per-algorithm and per-qubit-size breakdown; pooled 500k reference diagnostics; individual-QPU baselines; paired differences (B-A), (C-A), (C-R-A); negative-effect cases and weighted-disagreement behavior.

**Uncertainty:** take paired differences within matched cells and bootstrap algorithm-size groups as clusters. Replay draws or subsets from the same algorithm-size group are not independent logical workloads. Report the cluster count; if there are fewer than two clusters, do not invent confidence intervals. Analyze how effects vary by qubit size and algorithm, not only global averages.

**Plots and artifacts:** fidelity-vs-total-shots curves by policy/allocation/subset size; machine-readable summary.csv, stratified.csv and paired_effects.csv; metadata manifest, pooled-reference diagnostics and Markdown report. Large per-scenario observations remain local; compact reports can be committed and pushed automatically.

## Publication and reproducibility rules

Run code from an authenticated Git checkout with the restored, checksum-verified QSimBench++ archive. Publish only full runs with original-circuit verification; the command rejects publishing fixture and explicitly truncated smoke runs. No secret tokens go into files or committed results. The caller's existing Git authentication is used for push. A Git push failure is explicitly reported; it is not considered successful publication.

The RQ0 study **does not test stopping or adaptive allocation**. RQ1 and RQ2 are future work and must use their own frozen protocols. Any alteration of budgets, lambda/rho, split logic, or reference method after viewing the test data must be registered as an amendment, not retroactively represented as preregistered.

## Pre-execution checklist

- [x] Implement and run aggregation unit tests and a synthetic end-to-end fixture.
- [ ] Run complete restored QSimBench++ dataset integration; external dependencies and the full archive were not available to this assistant runtime.
- [ ] Review exact-reference compatibility and original-circuit checks across all 88 algorithm-size groups.
- [ ] Produce and examine full held-out reports.
- [ ] Commit and push full benchmark results.
