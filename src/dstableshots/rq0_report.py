"""Analysis and publication-sized reports from raw RQ0 replay observations."""
from __future__ import annotations
import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path
import numpy as np

SUMMARY_FIELDS = ["split", "allocation", "budget", "subset_size", "policy",
                  "n", "mean_tvd", "median_tvd", "p95_tvd", "success_at_0p05",
                  "mean_pooled_ideal_tvd", "pooled_n"]
EFFECT_FIELDS = ["split", "allocation", "budget", "subset_size", "policy",
                 "n_clusters", "n_scenarios", "mean_delta_tvd_vs_uniform",
                 "cluster_ci95_low", "cluster_ci95_high"]
STRATA_FIELDS = ["split", "algorithm", "qubits", "allocation", "budget",
                 "subset_size", "policy", "n", "mean_tvd", "success_at_0p05"]

def aggregate(raw_path: Path):
    overall = defaultdict(list)
    pooled = defaultdict(list)
    strata = defaultdict(list)
    with gzip.open(raw_path, "rt", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            common = (row["split"], row["allocation"], int(row["budget"]),
                      int(row["subset_size"]), row["policy"])
            val = float(row["ideal_tvd"])
            overall[common].append(val)
            if row["pooled_ideal_tvd"]:
                pooled[common].append(float(row["pooled_ideal_tvd"]))
            strata[(row["split"], row["algorithm"], int(row["qubits"]),
                    *common[1:])].append(val)
    summaries = []
    for key in sorted(overall):
        values = np.asarray(overall[key], dtype=float)
        pool = pooled.get(key, [])
        summaries.append(dict(zip(SUMMARY_FIELDS, [*key, len(values),
            float(values.mean()), float(np.median(values)),
            float(np.quantile(values, 0.95)), float(np.mean(values <= 0.05)),
            float(np.mean(pool)) if pool else "", len(pool)])))
    groups = []
    for key in sorted(strata):
        values = np.asarray(strata[key], dtype=float)
        groups.append(dict(zip(STRATA_FIELDS, [*key, len(values),
            float(values.mean()), float(np.mean(values <= 0.05))])))
    return summaries, groups

def paired_effects(raw_path: Path, iterations: int = 1000):
    """Paired method-minus-uniform effects; bootstrap algorithm-size clusters."""
    sums = defaultdict(lambda: [0.0, 0])
    pending_key = None
    pending = {}
    n_scenarios = defaultdict(int)

    def consume(key, values):
        if key is None or not values or "uniform" not in values:
            return
        split, alg, size, subset, allocation, budget, repeat = key
        if allocation not in ("equal", "unequal"):
            return
        m = len(subset.split("+"))
        for policy in ("pool", "consensus", "robust_consensus"):
            if policy not in values:
                raise ValueError(f"Missing matched policy {policy} for {key}")
            outer = (split, allocation, int(budget), m, policy)
            cluster = (alg, size)
            stat = sums[(outer, cluster)]
            stat[0] += values[policy] - values["uniform"]
            stat[1] += 1
            n_scenarios[outer] += 1

    with gzip.open(raw_path, "rt", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            key = (row["split"], row["algorithm"], int(row["qubits"]),
                   row["subset"], row["allocation"], row["budget"], row["repeat"])
            if key != pending_key:
                consume(pending_key, pending)
                pending_key, pending = key, {}
            pending[row["policy"]] = float(row["ideal_tvd"])
    consume(pending_key, pending)
    groups = defaultdict(list)
    for (outer, cluster), (total, n) in sums.items():
        if n:
            groups[outer].append(total / n)
    output = []
    for outer in sorted(groups):
        cluster_means = np.asarray(groups[outer], dtype=float)
        mean = float(cluster_means.mean())
        low, high = "", ""
        if len(cluster_means) >= 2:
            rng = np.random.default_rng(20261026)
            ids = rng.integers(0, len(cluster_means), size=(iterations, len(cluster_means)))
            boots = cluster_means[ids].mean(axis=1)
            low, high = np.quantile(boots, [0.025, 0.975])
        output.append(dict(zip(EFFECT_FIELDS, [*outer, len(cluster_means),
            n_scenarios[outer], mean, low, high])))
    return output

def write_csv(path: Path, fields: list[str], rows: list[dict]):
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def plot_summary(summaries: list[dict], out: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    for allocation in ("equal", "unequal"):
        rows = [r for r in summaries if r["split"] == "test" and r["allocation"] == allocation]
        if not rows:
            continue
        fig, ax = plt.subplots(figsize=(8, 4.5))
        subset_sizes = sorted({int(r["subset_size"]) for r in rows
                               if int(r["subset_size"]) >= 2})
        for subset_size in subset_sizes:
            for policy in ("uniform", "pool", "consensus", "robust_consensus"):
                group = sorted((r for r in rows if r["subset_size"] == subset_size
                                and r["policy"] == policy), key=lambda r: r["budget"])
                if group:
                    ax.plot([r["budget"] for r in group], [r["mean_tvd"] for r in group],
                            marker="o", label=f"{policy} M={subset_size}")
        ax.set_xscale("log")
        ax.set_xlabel("Total shots across QPUs (log scale)")
        ax.set_ylabel("Mean TVD to exact ideal reference")
        ax.set_title(f"RQ0 - {allocation} allocation (held-out workloads)")
        ax.grid(alpha=0.2)
        ax.legend(fontsize=6 if len(subset_sizes)>3 else 7,
                  ncol=4 if len(subset_sizes)>3 else 2)
        fig.tight_layout()
        fig.savefig(out / f"fidelity_vs_shots_{allocation}.png", dpi=140)
        plt.close(fig)

def analyze(raw_dir: Path, out_dir: Path):
    out_dir.mkdir(parents=True, exist_ok=True)
    rows, strata = aggregate(raw_dir / "observations.csv.gz")
    write_csv(out_dir / "summary.csv", SUMMARY_FIELDS, rows)
    write_csv(out_dir / "stratified.csv", STRATA_FIELDS, strata)
    effects = paired_effects(raw_dir / "observations.csv.gz")
    write_csv(out_dir / "paired_effects.csv", EFFECT_FIELDS, effects)
    for name in ("manifest.json", "reference_diagnostics.json"):
        (out_dir / name).write_bytes((raw_dir / name).read_bytes())
    plot_summary(rows, out_dir)
    cfg = json.loads((raw_dir / "manifest.json").read_text())
    test = [r for r in rows if r["split"] == "test"]
    lines = [
        f"# RQ0 results - {cfg['run_id']}", "",
        f"- Dataset: **{cfg['source']}**; snapshot: {cfg.get('dataset_archive_commit')}",
        f"- Status: {'SMOKE/PARTIAL - not scientific evidence' if cfg['partial'] else 'FULL experimental execution'}",
        f"- Scenarios: {cfg['scenarios']}; observation rows: {cfg['observations']}",
        f"- Budgets: {cfg['budgets']} total shots; repeats: {cfg['repeats']}",
        f"- Consensus lambda: {cfg['lambda_consensus']}; shrinkage: {cfg['shrinkage']}",
        "- Main reference: exact ideal probabilities; secondary: equivalent pooled 500k empirical ideal.",
        "- Ideal references are NOT supplied to aggregation policies.",
        "- Conditional count resampling is NOT true chronological measurement replay.",
        "", "## Held-out summary", "",
        "| Allocation | QPUs | Total shots | Policy | Mean ideal TVD | TVD <= 0.05 | N |",
        "|---|---:|---:|---|---:|---:|---:|",
    ]
    for r in test:
        lines.append(f"| {r['allocation']} | {r['subset_size']} | {r['budget']} | {r['policy']} | "
                     f"{r['mean_tvd']:.5f} | {r['success_at_0p05']:.1%} | {r['n']} |")
    lines += ["", "## Interpretation safeguards", "",
              "- Device agreement is not proof of ideal fidelity.",
              "- A and B coincide under exactly equal per-QPU shots.",
              "- For two QPUs, symmetric leave-one-out TVD produces equal consensus weights.",
              "- This experiment measures total measurement cost, not latency.",
              "- Paired effects resample algorithm-size clusters; synthetic draws are not independent circuits.",
              "- Negative or adverse effects must be reported.", "",
              "## Files", "",
              "- summary.csv: overall results by split, method, budget and subset size.",
              "- stratified.csv: algorithm/qubit-size breakdown.",
              "- paired_effects.csv: paired effects and clustered bootstrap intervals.",
              "- fidelity_vs_shots_*.png: held-out mean TVD curves.",
              "- manifest.json: reproducibility parameters.",
              "- reference_diagnostics.json: ideal-reference checks.",
              "- Full raw observations remain local in outputs/rq0/<run-id>/.", ""]
    (out_dir / "REPORT.md").write_text("\n".join(lines), encoding="utf-8")
