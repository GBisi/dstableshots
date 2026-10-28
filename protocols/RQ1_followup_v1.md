# RQ1 follow-up v1 — mechanism and actual-cost controls

**Defined:** 2026-10-28. **Status:** NEW exploratory design; no full source-data execution claimed. The original RQ1, RQ1 relative-degradation and RQ1-E outputs remain immutable.

## Motivation
The original RQ1 hierarchical policy H both monitors local/global stability and pauses locally stable QPUs. Consequently, comparing H and G does not isolate the hierarchical termination predicate from local suspension. Separately, fixed F uses the full budget ceiling whereas adaptive policies consume fewer shots. The attached StableShots paper reports patience five for its selected configuration, while DSS RQ1 uses patience three; those should be explicitly contrasted, not retroactively equated.

## Controls
- **H-mon:** all QPUs continue the frozen round-robin schedule while their local detectors are monitored. Terminate when the global detector fires, ALL local detectors fire, or the ceiling is reached. Unlike H, local stability never suspends a QPU. This isolates the hierarchical stop predicate against G; H versus H-mon isolates the local-suspension mechanism.
- **H-pause:** the existing H policy, unchanged.
- **G and L:** existing global and independent policies, unchanged.
- **F-cost(policy):** after a policy finishes with N total shots, run the fixed equal-slot schedule on the *same* backend streams using exactly N shots and the same merge regime. Treat this as an **offline actual-cost diagnostic**, not a deployable oracle or an advance-budget policy: the comparator's N is learned after observing the policy's stopping event.
- **Patience:** three (frozen DSS configuration) versus five (selected configuration reported in StableShots QSET26), with lookback three, batch 50, and epsilon 0.005 primary; epsilon 0.01 optional secondary.

## Validation infrastructure

All validation is manual and local/DGX-only. This follow-up does not introduce GitHub Actions or use GitHub CI results as evidence. Existing repository-wide workflows are outside this research change.

## Evaluation and caveats
Use the pinned QSimBench++ archived data, exact noiseless reference only for offline evaluation, common synthetic independent replay streams conditional on the recorded noisy histograms, three repeats, and held-out workload groups. Minimum pilot of 200 target-circuit shots/QPU is counted in all distributed costs. Preserve frozen uniform and consensus-pilot weights. Compare H-mon vs G, H-pause vs H-mon, and each adaptive policy against its matched-cost F-cost comparator in **signed ideal TVD** and shot differences. The matched-cost comparator has zero cost difference by construction, so claim only fidelity differences, not shot savings. Report early-stop-only outcomes, p95, and uncertainty clustered by algorithm–size group. Declare practical noninferiority margins on separate validation material before confirmatory testing.

The matched fixed comparator depends on adaptive N; it therefore is not an independent executable stopping policy. If repurposed into a deployable recommendation, replace it with independently selected fixed budgets on validation. The original high-cap F remains necessary for conventional ceiling-based analysis.

This follow-up is exploratory: held-out source outcomes from prior RQ1/RQ1-E experiments have already been inspected. A fresh independent source campaign or held-out workload families are needed for new confirmatory claims.
