# Derived QPU-composition tables

All three tables are deterministic transformations of [the archived exact-subset results](../by_exact_subset.csv). They contain **no fresh simulation data** and no fitted or oracle-selected runtime policy.

The source is the full 247-subset RQ0 v2 test split, **equal** shot allocation. For every size M and budget B the source reports an ensemble's aggregate *mean* ideal TVD over the same circuit-group population; the downstream contrast subtracts those means, not matched individual shot streams.

**Add-one table:** For each M=2..7, take every existing subset S of size M, and each QPU q not in S. Compute the signed difference between mean ideal TVD of S∪{q} and S **at the same total budget B and policy**. Aggregate over all such edges, yielding 120 edges per named q across M=2..7 and all 960 edge types per B/policy.

**Replacement table:** For each M=2..7, each subset S, and each ordered pair q∈S, r∉S, compute the mean TVD of (S\{q})∪{r} minus S at fixed M=|S|, B=40k. The number of contexts per ordered replacement is C(6,M−1); comparisons are overlapping and dependent.

**Subset dispersion:** At each M and B, report min/max/SD across all C(8,M) named-subset means, and the number retrospectively beating the all-eight configuration's mean at the same B and policy.

The original RQ0 v2 policy is deployable **only as aggregation**, not as ideal-informed subset selection. This analysis uses the ideal distribution *after execution* to evaluate configuration changes and must not be presented as a deployable policy.

Derived tables cover all six total-shot budgets and both uniform and full consensus merging. No new confidence intervals are inferred; subset overlap and the reused noisy-source histogram require appropriate clustered inference for new claims.