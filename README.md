# Distributed StableShots (DSS)

Research into **ideal output-distribution fidelity versus total executed shots** for heterogeneous noisy quantum backends. Latency, queues, financial cost and provider pricing are out of scope.

## Current scientific status (reviewed 2026-11-06)

**RQ0, RQ1, RQ1-E, RQ1 mechanism follow-up, and RQ2 have completed source-data results.** RQ1-E and RQ2 are exploratory / post-hoc, not independent confirmations. The objective remains **ideal-output TVD versus total executed shots**, alongside **signed degradation relative to paired full-budget ideal TVD** (a separate fidelity-preservation metric). No calibration circuits, latency or provider pricing are part of these studies.

- [Evidence synthesis, limitations, and corrective decisions](docs/EVIDENCE_SYNTHESIS_2026-11-06.md)
- [QPU identity and combination analysis guide](docs/QPU_MEMBERSHIP_REVIEW.md)
- [Completed existing-data QPU composition / RQ2 scaling reanalysis](results/composition/composition-review-2026-11-06/REPORT.md)
- [Completed fixed single-QPU backend evidence](docs/QPU_SINGLETON_BENCHMARK_ANALYSIS_2026-11-06.md)
- [Prospective local-information validation protocol — draft](protocols/RQ2_LOCAL_INFORMATION_CONFIRMATION_v1.md)

**No wholesale rerun of RQ0 or RQ1 is recommended.** RQ0 exhausts sizes 2–4; RQ1-E exhausts sizes 2–8. More QPU subsets in RQ0 would test a *different* continuously recomputed aggregation experiment, not repair an RQ1 coverage gap.

## RQ0 exhaustive v2 — completed and analyzed

The [frozen exploratory RQ0 v2 protocol](protocols/RQ0_exhaustive_v2.md) evaluates **all 247 subsets of sizes 2–8**, across all 88 algorithm-size groups, five seeds, two allocations, six total-shot ceilings (10k–100k) and three draws with four calibration-free mergers. **All 15,713,280 policy records and 88 audited raw shards have been published.** The results are source-conditional and exploratory; historical RQ0 v1 remains unchanged.

- [Completed RQ0 v2 results](results/rq0/dss-full-20261106/REPORT.md)
- [Detailed scaling and QPU composition report with plots](results/rq0/dss-full-20261106/scaling_composition/REPORT.md)
- [Archived consensus-weight mechanism diagnostic — execution guide](docs/RQ0_WEIGHT_MECHANISM_EXECUTION.md). Uses all 88 immutable shards and the 100k singleton controls to measure actual learned weights and offline source-quality alignment. **Implemented; execution pending on the DGX.**
- [Completion manifest](results/rq0/dss-full-20261106/analysis_manifest.json)

- [Exhaustive full-universe rule for future DSS questions](docs/EXHAUSTIVE_SCOPE.md)
- [RQ0 v2 runner](scripts/run_rq0.py) (use `--study v2 --min-subset 2 --max-subset 8`)
- [RQ0 v2 exact-subset, algorithm and qubit-size reporter](src/dstableshots/rq0_exhaustive_report.py)

## RQ0: completed and published (historical v1)

The calibration-free aggregation study evaluated uniform merging, count pooling, TVD consensus and robust consensus on QSimBench++'s eight noisy fake backends.

- [Frozen RQ0 protocol](protocols/RQ0_v1.md)
- [RQ0 execution guide](docs/RQ0_EXECUTION.md)
- [Completed RQ0 held-out results and CPU/RAM profile](results/rq0/rq0-v1-full-4w/REPORT.md)
- [RQ0 paired policy comparisons](results/rq0/rq0-v1-full-4w/paired_effects.csv)

## RQ1: completed; exploratory follow-up in development

RQ1 compares **F (fixed shots)**, **L (independent local stopping)**, **G (global stopping)**, **H (hierarchical stopping)**, and fixed/StableShots single-QPU controls. Main merging rule is uniform; secondary is 200-shot-pilot **frozen** consensus. CPU and RAM are monitored for shared-DGX capacity planning, **not** as scientific performance objectives.

- [Frozen RQ1 experimental protocol](protocols/RQ1_v1.md)
- [RQ1 installation, smoke tests, full run and GitHub push](docs/RQ1_EXECUTION.md)
- [RQ1 runner](scripts/run_rq1.py), [stopping core](src/dstableshots/rq1_core.py), [analysis](src/dstableshots/rq1_report.py)
- [1/4/8 worker CPU/RAM benchmark script](scripts/benchmark_rq1_workers.py)

**Status 2026-10-28:** The frozen original RQ1 study is complete (887,040 recorded policy observations). See [full results](results/rq1/rq1-v1-full-4w_new/REPORT.md) and [post-hoc relative fidelity study](results/rq1_relative_degradation/rq1-v1-full-4w-new-relative-v1c/REPORT.md). Synthetic iid replay, not live-QPU data; further replication required for confirmatory claims.

The primary data source is [QSimBench++](https://github.com/GBisi/qsimbenchplusplus), the immutable \`mqt_4_14_cpu\` archive pinned to commit \`90920baa018f408725bc58b1570199b163b90a06\`. Its aggregate counts have no real shot order; RQ1 is synthetic conditional replay.

## RQ1-E: exploratory exhaustive backend-subset sensitivity

A post-hoc extension of RQ1 enumerates **all 247 combinations of 2–8 noisy backends**, plus eight individual QPU controls, at common total-shot ceilings. It studies subset-size effects, the identity of selected QPUs, and all **960 matched nested S-to-S+QPU** comparisons, while preserving the original stopping and merging policies. Signed fidelity degradation is measured **relative to matched fixed-shot ideal TVD**, with 1%/5% tolerance rates. Ideal distributions are not used by deployable policies.

- [Exhaustive protocol](protocols/RQ1_exhaustive_subsets_v1.md)
- [DGX execution and CPU/RAM runbook](docs/RQ1_EXHAUSTIVE_EXECUTION.md)
- [Streaming size/membership analysis](src/dstableshots/rq1_exhaustive_report.py)
- [Exhaustive subset fixture tests](tests/test_rq1_exhaustive.py)

**Status 2026-10-28:** The exhaustive six-ceiling RQ1-E simulation is complete (31,553,280 recorded policy observations, 247 multi-QPU subsets). See [completed exploratory results](results/rq1_exhaustive/rq1e-v11-six-ceilings-16w/REPORT.md). This extension is post-hoc and not an independent confirmation of the original hypothesis. The historical [RQ1-E parameter decision note](docs/RQ1E_PARAMETER_DECISION.md) explains the grid review that preceded the frozen six-ceiling protocol. The completed run used 16 workers; its raw observations remain locally archived rather than published to GitHub. Original RQ1 and RQ1-E results are distinct, immutable experiments.

## RQ1 mechanism follow-up (completed; published)

The [RQ1 follow-up protocol](protocols/RQ1_followup_v1.md) and [execution guide](docs/RQ1_FOLLOWUP_EXECUTION.md) introduce an opt-in [runner](scripts/run_rq1_followup.py) that isolates hierarchical monitoring from local suspension, tests patience five alongside patience three, and adds an offline fixed-at-actual-cost comparator. These are new controls; existing frozen RQ1/RQ1-E results and definitions remain unchanged.

## RQ2: exhaustive-subset adaptive allocation — completed; exploratory

The [frozen RQ2 protocol](protocols/RQ2_v1.md) separates **A: exactly matched total-shot budgets** from **B: global stopping with common total-shot checkpoints**. Four schedulers are compared: static uniform, static pilot, DSS-HA local-change priority, and VAR-HA variance-reduction priority. Fixed weights are uniform or pilot-frozen consensus; 200 pilot shots per QPU count towards the budget.

**Status 2026-11-06:** Full 88-group / 255-nonempty-subset design and analysis complete: **52,588,800 policy observation rows** (not independent hardware executions); [analysis manifest](results/rq2/rq2-exhaustive-v1/analysis_manifest.json) records `status: complete`. See [RQ2 results](results/rq2/rq2-exhaustive-v1/REPORT.md), [fixed-budget comparisons](results/rq2/rq2-exhaustive-v1/fixed_paired_effects.csv), and [stopping frontier](results/rq2/rq2-exhaustive-v1/stopping_frontier.csv). All findings are **exploratory** because the archive was already inspected in earlier studies.

At 40k total shots with frozen consensus, mean ideal TVD for static uniform / DSS-HA / VAR-HA / static pilot is respectively **0.271821 / 0.271768 / 0.271763 / 0.271760**. Local-change allocation does not outperform simpler variance-aware baselines. Global stopping saves ~42% of total shots for this setting, with a small average increase in ideal TVD but nonzero adverse tails. Keep *absolute ideal fidelity* separate from *degradation relative to matched full-budget fidelity*.

**Post-hoc matched-shot stopping diagnostic (implemented, not executed):** The original RQ2 B frontier comparisons have unequal realized shot counts. [Read-only RQ2-B equal-executed-shot scorer](scripts/analyze_rq2_matched_stop_cost.py) reconstructs the static-uniform prefix at each stopped policy's exact shot count, with independent source-replay integrity checks; see [DGX instructions](docs/RQ2_MATCHED_STOP_COST.md). This is an exploratory analysis, not an amendment to frozen RQ2 or independent confirmation.

**Full RQ2-B matched-shot follow-up (implemented, execution pending):** a [resumable 88-workload read-only scorer](scripts/run_rq2_matched_campaign.py) and [workload-cluster report generator](src/dstableshots/rq2_matched_full_report.py) extend the [verified 1,800-row smoke](results/rq2_matched_cost/rq2b-matchedcost-smoke-g000-s240-255/) to all 247 distributed subsets at B=40k, ε=.005 and patience 3. Expected coverage is 2,608,320 matched stopped-policy comparisons and 652,080 original-uniform self-checks. The [DGX execution guide](docs/RQ2_MATCHED_FULL_EXECUTION.md) describes validation, resume, resource monitoring and safe compact publication. No new scheduler simulation or independent hardware data is introduced.

**Paper evidence gaps 1/3/4 (implemented; DGX validation pending):** a new, explicitly exploratory [frozen follow-up protocol](protocols/PAPER_GAPS_1_3_4_v1.md) and [resumable DGX runner](scripts/run_paper_gaps.py) test (G1) paired single-device competitiveness with validation-trained and paid pilot-based selection on 67 corrected test workloads, (G3) source 100k-histogram multinomial-bootstrap uncertainty, and (G4) RQ1-E original 50×M shot versus common 200-total-shot global detector checks. Fixed-cost G1 replay is checked against archived RQ1-E F. Scientific raw outputs remain ignored; [smoke/full execution](docs/PAPER_GAPS_1_3_4_EXECUTION.md) must pass before results or conclusions are claimed. No independent data collection is planned.

**Important raw split-label correction:** 29 RQ2 workload labels in original archived run CSVs used the replay RNG seed rather than the RQ1 split seed. The published analysis corrects this using [corrected_split_labels.csv](results/rq2/rq2-exhaustive-v1/corrected_split_labels.csv) and [workload_splits.csv](results/rq2/rq2-exhaustive-v1/workload_splits.csv). Use **corrected analysis labels**, never uncorrected raw `split` fields. Immutable raw results are not rewritten.

- [Allocation core](src/dstableshots/rq2_core.py), [original shard runner](scripts/run_rq2.py), [auditing](src/dstableshots/rq2_audit.py), [campaign execution guide](docs/RQ2_CAMPAIGN.md)
- [Prospective study of incremental local convergence value](protocols/RQ2_LOCAL_INFORMATION_CONFIRMATION_v1.md)

## Unified exhaustive campaign runner — implemented, results pending

- **One entrypoint:** [scripts/run_all_campaigns.py](scripts/run_all_campaigns.py).
- **November 6 first-shard recovery:** the `single_observations` manifest expectation was corrected without changing saved measurement results. A regression test and a guarded audit-only fingerprint migration recover the original `ae/4` output. See [recovery instructions](docs/RUN_ALL_CAMPAIGNS.md#recovery-note--rq0-first-shard-audit-fix-2026-11-06).
- **Complete execution guide and command:** [docs/RUN_ALL_CAMPAIGNS.md](docs/RUN_ALL_CAMPAIGNS.md).
- **Final streaming analyses:** [scripts/analyze_all_campaigns.py](scripts/analyze_all_campaigns.py).
- **Focused execution safety tests:** [tests/test_all_campaigns.py](tests/test_all_campaigns.py).

This resumable controller automates **88 RQ0-v2 shards** (15,713,280 policy observations) and **1,408 independent-confirmation shards** (31,553,280 observations), each covering the full 247-subset population across all circuit families and sizes. Every audited completed raw shard is automatically pushed to GitHub main with a commit message **starting with its stage-completion percentage**, e.g. `[001.14% RQ0v2]` or `[000.07% Confirmation]`. Final full-stage scientific reports receive `[100.00% ...]` commits.

**Status:** runner, final-report generators and focused tests are committed, **but these new full campaigns have not yet been executed**. The RQ0 v2 stage can use the restored source dataset. Independent confirmation refuses the inspected source and requires a separately generated/attested new source with different circuit instances and/or backend noise. It cannot be started by merely replaying the original histograms. Use `--stage rq0` now; use `--stage both` once the fresh dataset and provenance are available.


Raw run files remain under the ignored \`outputs/\` working directory,
while **all files of each successfully completed real-source run** are
losslessly compressed, split into 32-MiB parts, SHA-256 indexed, and
committed/pushed directly to \`main\` under
\`results/raw_archive/<rq>/<run-id>/\`. The shared
[raw archiver](scripts/publish_raw.py) can backfill prior completed RQ0,
RQ1, RQ1-E, RQ1-follow-up and RQ2 outputs without rerunning experiments.
Fixture tests do not publish. Git repository size will grow with the
full RQ2 factorial; benchmark storage before scaling. No GitHub Actions
or PRs are used by this raw-publication mechanism.
