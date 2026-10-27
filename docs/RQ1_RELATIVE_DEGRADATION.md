# RQ1: ideal-TVD degradation relative to fixed-shot execution (post-hoc)

[Analysis protocol](../protocols/RQ1_relative_degradation_v1c.md). This supplements, **does not overwrite**, the published [original RQ1 full-run report](../results/rq1/rq1-v1-full-4w_new/REPORT.md).

The original RQ1 run already contains ideal TVD for **every fixed and stopping policy on the same per-QPU replay streams**. We can calculate additional ideal-TVD degradation and relative **1% and 5% tolerances** using the **existing raw CSV**. No renewed sampling, Qiskit statevectors, or QPU simulations are required.

On DGX:

~~~bash
cd /raid/g.bisicchia/dstableshots
git pull --ff-only
source .venv/bin/activate
python -m pytest -q tests/test_rq1_relative_degradation.py

python scripts/analyze_rq1_relative_degradation.py \
  --source outputs/rq1/rq1-v1-full-4w_new/observations.csv.gz \
  --run-id rq1-v1-full-4w-new-relative-v1c
~~~

Outputs are compact and written to
\`results/rq1_relative_degradation/rq1-v1-full-4w-new-relative-v1c/\`:

- \`REPORT.md\`: illustrative four-QPU, 40k-shot, frozen-consensus primary configuration with relative 1%/5% pass rates, including **early-stopped-only** rates.
- \`summary.csv\`: all configurations; signed \`d_A - d_F\`, per-trial relative thresholds, shot savings, p95 delta and fraction of worsened trials.
- \`stratified.csv\`: algorithm/size stratification.
- \`cluster_bootstrap.csv\`: 95% intervals from algorithm-size clustered resampling.
- \`manifest.json\`: original source-run metadata and explicit **post-hoc analysis** label.

If results look correct, and you wish to publish:

~~~bash
git add results/rq1_relative_degradation/rq1-v1-full-4w-new-relative-v1c
git commit -m "results(rq1): post-hoc relative 1%/5% stopping degradation"
git fetch origin
git rebase origin/main
git push origin HEAD:main
~~~

**Definitions:** \`d_F=TVD(F, ideal)\`, \`d_a=TVD(stopped, ideal)\`, \`delta=d_a-d_F\`. The **relative 1% tolerance** is \`delta <= 0.01*d_F\` and the **relative 5% tolerance** is \`delta <= 0.05*d_F\` in each paired trial. This is not the previous operational criterion \`d_a<=0.05\` and does not assert attainability of the ideal distribution.

The identical-ideal-reference construction ensures that systematic noisy bias contributes to both d values, while the delta isolates the effect of stopping relative to full-budget execution. It does not remove the reference's relevance, nor make the percentage ratios robust when \`d_F\` is close to zero. The report includes absolute signed TVD differences for that reason.
