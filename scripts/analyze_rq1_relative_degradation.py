#!/usr/bin/env python3
"""Post-hoc RQ1 relative TVD-degradation audit against matched fixed-shot baselines.

Uses already-recorded per-trial ideal TVDs. Never changes the frozen RQ1 run.
"""
from __future__ import annotations
import argparse
import csv
import gzip
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MAIN = ("split", "merger", "budget", "epsilon", "subset_size", "method")
SUMMARY_FIELDS = (*MAIN, "n", "n_early", "mean_shots", "mean_savings_pct",
                  "mean_fixed_ideal_tvd", "mean_policy_ideal_tvd",
                  "mean_delta_ideal_tvd", "median_delta_ideal_tvd",
                  "p95_delta_ideal_tvd", "mean_relative_delta_pct_when_defined",
                  "n_zero_fixed_tvd", "fraction_worse",
                  "within_relative_1pct_all", "within_relative_5pct_all",
                  "within_relative_1pct_early", "within_relative_5pct_early")
STRATA_FIELDS = ("split", "algorithm", "qubits", *MAIN[1:], "n",
                 "mean_shots", "mean_delta_ideal_tvd",
                 "within_relative_1pct_all", "within_relative_5pct_all",
                 "within_relative_1pct_early", "within_relative_5pct_early")
EFFECT_FIELDS = (*MAIN, "n_clusters", "n_trials", "mean_delta_ideal_tvd",
                 "ci95_delta_low", "ci95_delta_high",
                 "within_relative_1pct_all", "ci95_within_1pct_low",
                 "ci95_within_1pct_high", "within_relative_5pct_all",
                 "ci95_within_5pct_low", "ci95_within_5pct_high")


def matched_comparisons(path):
    """Yield matched policies without holding all replay rows in memory."""
    pending_key = None
    pending = {}

    def emit(key, values):
        if key is None:
            return
        split, alg, qubits, seed, subset, budget, repeat, epsilon, merger = key
        baseline = "F-single" if merger == "single" else "F"
        methods = ("SS-single",) if merger == "single" else ("L", "G", "H")
        expected = {baseline, *methods}
        if set(values) != expected:
            raise ValueError(f"Missing or unexpected policy for {key}: {set(values) ^ expected}")
        fixed = float(values[baseline]["ideal_tvd"])
        if fixed < 0:
            raise ValueError("Invalid fixed-shot TVD")
        for method in methods:
            observed = values[method]
            got = float(observed["ideal_tvd"])
            shots = int(observed["shots"])
            if shots > budget or shots < 1:
                raise AssertionError("Invalid shot accounting")
            delta = got - fixed
            # A positive delta means degradation; a negative delta is an improvement.
            # For fixed TVD=0, zero degradation passes, any positive degradation fails.
            within1 = float(delta <= .01 * fixed)
            within5 = float(delta <= .05 * fixed)
            relative_pct = 100.0 * delta / fixed if fixed > 0 else float("nan")
            yield {
                "split": split, "algorithm": alg, "qubits": qubits,
                "dataset_seed": seed, "subset": subset, "budget": budget,
                "repeat": repeat, "epsilon": epsilon, "merger": merger,
                "subset_size": len(subset.split("+")), "method": method,
                "shots": shots, "fixed_ideal_tvd": fixed,
                "policy_ideal_tvd": got, "delta_ideal_tvd": delta,
                "relative_delta_pct": relative_pct, "within1": within1,
                "within5": within5, "early": float(shots < budget),
            }

    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = (row["split"], row["algorithm"], int(row["qubits"]),
                   int(row["dataset_seed"]), row["subset"], int(row["budget"]),
                   int(row["repeat"]), float(row["epsilon"]), row["merger"])
            if key != pending_key:
                yield from emit(pending_key, pending)
                pending_key, pending = key, {}
            if row["method"] in pending:
                raise ValueError("Duplicate policy in matched trial")
            pending[row["method"]] = row
    yield from emit(pending_key, pending)


def _measure(entries):
    # columns: shots, fixed, stopped, delta, relative_pct, pass1, pass5, early
    v = np.asarray(entries, dtype=float)
    early = v[:, 7] > 0
    positive_reference = np.isfinite(v[:, 4])
    return {
        "n": len(v), "n_early": int(early.sum()),
        "mean_shots": float(v[:, 0].mean()),
        "mean_savings_pct": float(np.mean(100 * (1 - v[:, 0] / v[:, 8]))),
        "mean_fixed_ideal_tvd": float(v[:, 1].mean()),
        "mean_policy_ideal_tvd": float(v[:, 2].mean()),
        "mean_delta_ideal_tvd": float(v[:, 3].mean()),
        "median_delta_ideal_tvd": float(np.median(v[:, 3])),
        "p95_delta_ideal_tvd": float(np.quantile(v[:, 3], .95)),
        "mean_relative_delta_pct_when_defined": (
            float(v[positive_reference, 4].mean()) if positive_reference.any() else ""
        ),
        "n_zero_fixed_tvd": int((~positive_reference).sum()),
        "fraction_worse": float(np.mean(v[:, 3] > 0)),
        "within_relative_1pct_all": float(v[:, 5].mean()),
        "within_relative_5pct_all": float(v[:, 6].mean()),
        "within_relative_1pct_early": float(v[early, 5].mean()) if early.any() else "",
        "within_relative_5pct_early": float(v[early, 6].mean()) if early.any() else "",
    }


def summarize(comparisons):
    groups = defaultdict(list)
    strata = defaultdict(list)
    clusters = defaultdict(lambda: [0.0, 0.0, 0.0, 0])
    count = 0
    for row in comparisons:
        outer = tuple(row[k] for k in MAIN)
        extra = (row["algorithm"], row["qubits"])
        entry = (row["shots"], row["fixed_ideal_tvd"],
                 row["policy_ideal_tvd"], row["delta_ideal_tvd"],
                 row["relative_delta_pct"], row["within1"], row["within5"],
                 row["early"], row["budget"])
        groups[outer].append(entry)
        strata[(row["split"], *extra, *outer[1:])].append(entry)
        stat = clusters[(outer, extra)]
        stat[0] += row["delta_ideal_tvd"]
        stat[1] += row["within1"]
        stat[2] += row["within5"]
        stat[3] += 1
        count += 1
    summary = []
    for outer in sorted(groups):
        summary.append(dict(zip(MAIN, outer)) | _measure(groups[outer]))
    stratified = []
    for key in sorted(strata):
        stat = _measure(strata[key])
        fields = {x: stat[x] for x in (
            "n", "mean_shots", "mean_delta_ideal_tvd",
            "within_relative_1pct_all", "within_relative_5pct_all",
            "within_relative_1pct_early", "within_relative_5pct_early")}
        stratified.append(dict(zip(STRATA_FIELDS[:len(key)], key)) | fields)
    by_outer = defaultdict(list)
    for (outer, cluster), stat in clusters.items():
        by_outer[outer].append([stat[0]/stat[3], stat[1]/stat[3], stat[2]/stat[3]])
    paired = []
    for outer in sorted(by_outer):
        values = np.asarray(by_outer[outer], dtype=float)
        point = values.mean(axis=0)
        ci = [("", ""), ("", ""), ("", "")]
        if len(values) > 1:
            rng = np.random.default_rng(20261027)
            ids = rng.integers(0, len(values), size=(1200, len(values)))
            draws = values[ids].mean(axis=1)
            ci = [tuple(float(x) for x in np.quantile(draws[:, j], [.025, .975]))
                  for j in range(3)]
        paired.append(dict(zip(EFFECT_FIELDS, [
            *outer, len(values), sum(clusters[(outer, cluster)][3]
                                    for (_, cluster) in clusters if _ == outer),
            float(point[0]), *ci[0],
            float(point[1]), *ci[1],
            float(point[2]), *ci[2]])))
    return summary, stratified, paired, count


def _write(path, fields, records):
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True,
                        help="Existing ignored RQ1 observations.csv.gz on DGX")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out-root", type=Path, default=ROOT/"results"/"rq1_relative_degradation")
    args = parser.parse_args()
    if not args.run_id.replace("-", "").replace("_", "").isalnum():
        parser.error("Invalid run ID")
    if not args.source.is_file():
        parser.error("Source RQ1 raw observations do not exist")
    target = args.out_root/args.run_id
    if target.exists():
        raise FileExistsError(f"Refusing to overwrite existing output: {target}")
    summary, strata, paired, count = summarize(matched_comparisons(args.source))
    target.mkdir(parents=True)
    _write(target/"summary.csv", SUMMARY_FIELDS, summary)
    _write(target/"stratified.csv", STRATA_FIELDS, strata)
    _write(target/"cluster_bootstrap.csv", EFFECT_FIELDS, paired)
    original_manifest = args.source.parent/"manifest.json"
    manifest = json.loads(original_manifest.read_text()) if original_manifest.exists() else {}
    (target/"manifest.json").write_text(json.dumps({
        "source": str(args.source.resolve()),
        "source_manifest": manifest,
        "utc_analyzed": datetime.now(timezone.utc).isoformat(),
        "protocol": "protocols/RQ1_relative_degradation_v1c.md",
        "paired_policy_observations": count,
        "metric": "TVD(policy, exact_ideal) - TVD(fixed, exact_ideal)",
        "relative_tolerances": [0.01, 0.05],
        "post_hoc": True,
    }, indent=2)+"\n")
    rows = [r for r in summary if r["split"]=="test" and r["merger"]=="consensus_frozen"
            and r["budget"]==40000 and r["epsilon"]==0.005
            and r["subset_size"]==4]
    lines = [f"# Post-hoc RQ1 paired relative-fidelity degradation — {args.run_id}", "",
             "The ideal circuit distribution is an offline diagnostic only. "
             "Stopping does not access it. This is an exploratory reanalysis, "
             "not the original preregistered primary endpoint.", "",
             "**Definition:** d_F=TVD(F,ideal), d_A=TVD(A,ideal); "
             "signed delta=d_A-d_F. Relative degradation is delta/d_F. "
             "A trial passes 1% or 5% when delta<=0.01*d_F or <=0.05*d_F.",
             "When d_F=0, only nonpositive delta passes; relative ratio is undefined.", "",
             "**IMPORTANT:** Passing does not establish closeness to ideal; "
             "it only bounds the additional error relative to paired fixed shots.",
             "Methods which did not actually stop early pass trivially; "
             "also inspect the early-stopped-only rates.", "",
             "## Held-out frozen consensus, 4 QPUs, B=40000, epsilon=0.005", "",
             "| Method | Shots | Mean signed delta TVD | Within 1% (all/early only) | Within 5% (all/early only) |",
             "|---|---:|---:|---:|---:|"]
    for r in rows:
        fmt = lambda value: "N/A" if value=="" else f"{value:.1%}"
        lines.append(f"| {r['method']} | {r['mean_shots']:.0f} | "
                     f"{r['mean_delta_ideal_tvd']:+.6f} | "
                     f"{fmt(r['within_relative_1pct_all'])} / "
                     f"{fmt(r['within_relative_1pct_early'])} | "
                     f"{fmt(r['within_relative_5pct_all'])} / "
                     f"{fmt(r['within_relative_5pct_early'])} |")
    lines += ["", "Clustered uncertainty: see cluster_bootstrap.csv (resamples algorithm-size groups).",
              "Algorithm-size breakdown: stratified.csv.",
              "Mean relative degradation is an average of per-trial ratios, "
              "not the ratio of the two mean TVDs.",
              "This report does not re-run source simulations or alter the original RQ1 outputs.",
              ""]
    (target/"REPORT.md").write_text("\n".join(lines))
    print(f"Reanalyzed {count} paired policy trials; outputs: {target}")


if __name__ == "__main__":
    main()
