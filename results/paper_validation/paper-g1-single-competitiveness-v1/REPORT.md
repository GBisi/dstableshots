# Paper-gap retrospective analysis: G1



Status: **complete** for the frozen full study.

Scored per-trial rows: 142,710.

Distinct algorithm-size workload groups: 67.



**Exploratory source-conditional evidence only:** the underlying QSimBench++ archive was previously inspected across RQ0/RQ1/RQ2. Clustering preserves dependent QPU subsets, five seeds and replay repetitions.



No new physical measurements; no independent confirmation. Effect intervals are unadjusted and do not justify declaring a winner from post-hoc multiple comparisons.



For G1, positive signed ΔTVD means the distributed fixed-B estimate is **worse** than the named single-device baseline. Validation-trained device selection uses noiseless validation labels acquired in the earlier archive, with that historical training overhead excluded. The medoid includes every target-circuit pilot in total cost.

For G3, the 100k empirical histogram bootstrap preserves observed support; it does not capture unseen outcomes, real drift or misspecification. RQ0 consensus weights are recomputed from all measured shots, unlike RQ1 pilot-frozen consensus.

For G4, negative Δshots means the 200-total-shot check stops earlier than the original 50*M-shot check. All other rules are identical; M=4 must exactly match as a positive control.
