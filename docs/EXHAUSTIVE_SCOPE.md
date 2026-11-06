# Exhaustive 247-subset research scope — effective 2026-11-06

Every **new** DSS experimental research question and scaling analysis on the eight-backend QSimBench++ source targets **all 247 subsets of 2–8 noisy backends**, all eight algorithms, sizes 4–14, and all five source seeds. Include eight singleton controls where a meaningful comparator exists. Do not extrapolate from a hand-picked subset without labeling it a smoke/diagnostic run.

**Existing exhaustive composition output:** [Completed matched add-one-device and RQ2 scaling reanalysis](../results/composition/composition-review-2026-11-06/REPORT.md) (all 960 add-one edge types; historical data only).

**Historical studies are immutable:** RQ0 v1 legitimately covered 154 subsets (sizes 2–4), but the new RQ0 v2 will cover all 247. RQ1-E and RQ2 already cover all 247; rerun only if a new prespecified causal design actually requires new streams, not to re-enumerate the same populations.

**Scaling must be analyzed, not merely enumerated:** Report effects by M, budget, algorithm, qubit size, and **exact backend membership**. At fixed *total* shots, larger M implies smaller sampling depth per device, so adding a QPU is a configuration-level effect (membership + changed split + possible changed merge weights). Analyze same-M replacements separately from S→S+QPU additions. Use effect heterogeneity and upper-tail adverse outcomes; do not rank QPUs from grand averages alone.

**Separate estimands:** (a) absolute `TVD(estimate, ideal)`; (b) for stopping, signed `TVD(stopped,ideal)-TVD(matched fixed-at-ceiling,ideal)` and relative tolerance among *actual early stops*; (c) *total executed shots* including same-job pilots. For RQ0 fixed-shot policies, metric (b) does not apply.

**Reproducibility:** Frozen full grids and checks; source commit pin; common deterministic stream seeds and subset order; checksum-audited raw archives; source-circuit equivalence; independent validation only with new uninspected data. A campaign may run on many bounded compute shards; scientific conclusions require verified complete coverage of all planned shards. Do not modify archived historical data or its recorded split labels.

**One specific stopping-clock correction:** RQ1-E compared 50*M shots per global round; in new studies use one common **200 total-shot checkpoint interval** for all M, as in RQ2. Do not retroactively restate the RQ1-E detector outcomes.

**Concern C intentionally excluded:** We are not altering the original finite-source-noisy-histogram treatment in this work.
