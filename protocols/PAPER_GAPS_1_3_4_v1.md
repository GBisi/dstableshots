# Paper-gap follow-ups v1 — single-QPU competitiveness, finite source, detector clock

**Registered 2026-11-09, after extensive inspection of RQ0/RQ1/RQ2 results.**
These are explicitly **exploratory sensitivity analyses** on the existing QSimBench++
mqt_4_14_cpu archive; not independent evidence, and not alterations to any
completed RQ0, RQ1-E or RQ2 observations. Never call a historically labelled
"test" workload an independent untouched holdout.

## Scientific objective and accounting

Target: ideal-noiseless output-distribution TVD versus the **total executed
target-circuit shot count** across every participating simulated QPU, including
pilots used for device selection or consensus weights. Exclude wall-clock
latency, device fee, queue wait and CPU/RAM from measured optimization
objectives. Original fake-backend histograms are stationary 100k-shot
aggregates; all new ordered streams are synthetic conditional IID replay.

**Primary cost:** B=40,000 total shots. **Sensitivity:** B=10,000 (when
specified). Noise data unchanged. Primary epsilon=0.005; lookback=3,
patience=3, batch=50, 200 target-circuit pilot shots per enrolled QPU.
Only ideal noiseless references are used offline, never by live policies.

**Inference:** within-workload same-replay paired TVD differences, adverse
signed-difference p95, fraction of cases where each policy is worse, and
95% bootstrap interval resampling whole algorithm-size workloads; overlapping
subset identities, five seeds and three replay repetitions are dependent
within clusters. Predefined descriptive minimum useful accuracy improvement
is 0.001 absolute TVD (retrospectively chosen; not originally preregistered).
No claims of generalization beyond the source archive.

## G1. Does distribution outperform an informed single-device baseline?

The original 88 algorithm/size workloads are partitioned into corrected
validation groups (prior training only) and corrected **test** groups
(evaluation only: expected 67 groups). Test workloads have five source
seeds, 3 synthetic IID replays, 40,000-shot budget, **all 70 four-QPU subsets
and one eight-QPU set** of the same fixed eight-backend pool. Validation
groups must NOT be scored against a selector trained on their own ideals. Frozen consensus and uniform merger
both included; four-QPU controls remain size-matched.

All methods in a matched trial see **identical backend synthetic stream
prefixes**, keyed by stable_seed(20261026,algorithm,qubits,source_seed,QPU,
budget,repeat,"rq1"). These are the original RQ1-E synthetic stream seeds.

Baseline policies:
- **Fixed_single_validation_global:** select from *members of each subset*
  the backend with the smallest average archive 100k-shot source TVD on
  RQ1-split **validation workload groups only**, evaluated on distinct test
  workloads. All available five source circuit seeds in training groups
  contribute. No current evaluation-workload ideal is used in selection.
  Device selected via minimum training mean TVD and lexicographic tie-break.
  The selected QPU executes all B shots. Its offline prior training requires
  ideal access and should be disclosed as a **cross-workload trained control,
  not a zero-overhead calibration-free device selection method**. Prior
  characterization cost is excluded and must be explicitly qualified.
- **Fixed_single_pilot_medoid:** spend 200 pilot target-circuit shots on EACH
  member QPU, then choose one whose empirical pilot distribution is closest
  in mean TVD to the other pilots. Spend all remaining shots B-M*200 on
  that device. Its own pilot is included in its estimate, so it has
  B-(M-1)*200 estimator shots while the total counted cost is exactly B.
  Lexicographic tie-break. No ideals seen online. For M=2, agreement is
  symmetric, so the rule reduces to a deterministic tie, not a reliability
  estimator.
- **Fixed_single_oracle_subset:** for each source circuit and replay, choose
  the member giving minimal ideal TVD at B shots. This is a **post-hoc oracle
  upper benchmark only** and cannot be used to claim a deployable winner.
- **Fixed_multi_uniform / Fixed_multi_consensus_frozen** at B, with
  precommitted equal per-device split and a counted 200-shot/device pilot.
- **Global_multi_uniform / Global_multi_consensus_frozen**: assess in
  the separately paired G4 experiment, using deterministic preselected
  2/4/8-QPU subsets and the same original RQ1-E global StableShots rule.
  This is a different-cost policy; report *both actual N and ideal TVD*,
  not an equal-fixed-cost superiority claim. G1 itself evaluates fixed-shot
  estimators to avoid duplicating the global-stopping simulation.

Primary G1 comparison is fixed multi versus selected single at exactly B,
separately for each selected-single policy. Use global multi as an
exploratory Pareto-frontier datapoint, never a fixed-cost comparison to the
single at B. Report selected-single B shots and all pilot overhead. Stratify
by M, circuit family and whether the global validator selected the same
device as the pilot-medoid; do not advertise a hindsight winner as online.

## G3. Uncertainty in the original 100k-shot noisy source histograms

For each algorithm family and size {4,14}, take five seeds (16 algorithm-size
workloads; these are preselected *by design*, not on outcome). One
deterministically hashed four-QPU subset per workload and the all-eight
configuration; 40k total shots, equal split, uniform vs **full-sample
recomputed consensus** (RQ0 estimator, distinct from RQ1 pilot-frozen
consensus). On each outer replicate, independently draw source counts
C_i^* ~ Multinomial(100000, C_i/100000) for each backend, then generate two
paired inner sets of empirical counts from the perturbed source
probabilities at exactly the same per-QPU allocation, estimating both
mergers from **the identical sampled counts**.

Freeze **32 outer source bootstrap replicates** per workload and **three
inner count replicates** per outer draw. Compare paired
TVD(consensus)-TVD(uniform) and the change in this contrast across source
replicates, mean, p95, and workload/outer spread. This is a plug-in
parametric/nonparametric multinomial sensitivity of the finite source
histograms, not an independent hardware confirmation. It cannot recover
unseen outcomes with zero empirical probability nor independent device
noise-model uncertainty. Original 100k original archive counts are never
changed. NO ideal-derived weights.

Required source bootstrap RNG key:
stable_seed("paper-g3",20261109,algorithm,size,source_seed,outer,backend)
and for inner sampling
stable_seed("paper-g3-inner",20261109,algorithm,size,source_seed,outer,
inner,backend). Selecting group/size and the hashed subset is independent
of ideal errors.

## G4. Does a common global detector clock alter cross-M conclusions?

For all 88 original workloads, five seeds, three IID replays, sizes
M=2, 4, 8, **four SHA-256-ranked subsets for each of M=2 and M=4 plus
the sole M=8 subset**, 40k shared shot budget, both frozen mergers,
epsilon=.005, lookback=3, patience=3.

Within every trial, use the *same precommitted equal per-QPU capacities*,
same RQ1-E synthetic source streams, same 200 counted pilots/QPU, and the
same merger weights frozen after the pilots. Compare **only the timing of
global detector checks**:
- Original round-based G: one check per complete round of 50*M total shots.
- Harmonized-clock G200: one check per 200 additional TOTAL shots; cyclic
  50-shot QPU batches, partial rounds allowed at checkpoints. 200 is the
  RQ2 common checking interval (not RQ1's M-dependent clock).

No local pausing or allocation reoptimization. Check snapshots at the pilot
and after each clock interval; both use the same lookback and patience. At
M=4 and B=40k, the policies must have **identical stops and estimates**, a
strong implementation control. At M=2 or 8, any differences in mean saving,
early-stop fidelity/p95/relative-degradation reflect clock granularity and
the causal timing of snapshots, not different noise or allocation policies.
Compare both stopped methods to the SAME fixed-B estimate (not matched-at-N
because that answers a different question). Report all and early-stop-only
5% relative-degradation tolerance; when no early stop, all-trial passing
is tautological.

## Reporting and execution

Process each algorithm-size group as a resumable local shard. Full summary
to results/paper_validation/<run-id>/ with SHA-256 source/analysis audit and
signed workload-cluster CIs. All raw matched observations remain in ignored
outputs/paper_validation/<run-id>/; publication only through
dstableshots.git_publish.publish_results, with no force-push.
Do not silently combine RQ0 full-sample consensus with RQ1 pilot-frozen
consensus, detector clocks with different N, or ideal-trained and
calibration-free baseline costs.

**Priority:** execute G1 first. If well-chosen single QPUs dominate across
family and size, adjust the paper's primary claim; do not mask the
comparison behind savings vs weaker baselines. Next G4 establishes
cross-size clock invariance/limits, and G3 adds uncertainty sensitivity.
