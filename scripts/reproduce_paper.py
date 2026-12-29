#!/usr/bin/env python3
"""Regenerate DSS manuscript tables and quantitative figures from archived summaries.

Read-only with respect to the input repository. No simulation or Git publication.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
RQ1 = ROOT / "results/rq1_exhaustive/rq1e-v11-six-ceilings-16w"
RQ0 = ROOT / "results/rq0/dss-full-20261106"
BUDGETS = (10000, 20000, 40000, 60000, 80000, 100000)
SIZES = tuple(range(2, 9))
B = 40000
BOOT_SEED = 20261027
NBOOT = 1200


def read_csv(path):
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def need(condition, message):
    if not condition:
        raise ValueError(message)


def workload_key(row):
    return row["algorithm"], int(row["qubits"])


def select_workloads(rows, filters, size, label):
    selected = {}
    for row in rows:
        if all(row[k] == str(v) for k, v in filters.items()):
            key = workload_key(row)
            need(key not in selected, f"Duplicate workload in {label}: {key}")
            selected[key] = row
    need(len(selected) == 88, f"{label}: expected 88 workloads, got {len(selected)}")
    expected = 5 * 3 * math.comb(8, size)
    need(all(int(r["n"]) == expected for r in selected.values()),
         f"{label}: unexpected per-workload observation count")
    for split, count in (("test", 67), ("validation", 21)):
        need(sum(r["split"] == split for r in selected.values()) == count,
             f"{label}: unexpected {split} workload count")
    return selected


def weighted(rows, field):
    total = sum(int(r["n"]) for r in rows)
    need(total > 0, f"No observations for {field}")
    return math.fsum(int(r["n"]) * float(r[field]) for r in rows) / total


def combine(rows):
    a = list(rows.values())
    result = {"n": sum(int(r["n"]) for r in a),
              "tvd": weighted(a, "mean_ideal_tvd")}
    if "mean_shots" in a[0]:
        result["shots"] = weighted(a, "mean_shots")
    return result


def compare_summary(summary, filters, calculated, label):
    rows = [r for r in summary if all(r[k] == str(v) for k, v in filters.items())]
    need(len(rows) == 2 and {r["split"] for r in rows} == {"test", "validation"},
         f"{label}: expected both split summaries")
    need(sum(int(r["n"]) for r in rows) == calculated["n"], f"{label}: count mismatch")
    need(math.isclose(weighted(rows, "mean_ideal_tvd"), calculated["tvd"], abs_tol=1e-10),
         f"{label}: workload and split TVD disagree")
    if "shots" in calculated:
        need(math.isclose(weighted(rows, "mean_shots"), calculated["shots"], abs_tol=1e-6),
             f"{label}: workload and split shots disagree")


def rel(a, ref):
    return 100 * (a - ref) / ref


def savings(a, ref):
    return -rel(a, ref)


def check(actual, expected, digits, label):
    need(abs(actual - expected) <= 0.5 * 10 ** (-digits) + 1e-12,
         f"{label}: calculated {actual}, manuscript {expected}")


def paired(a, ref, field):
    need(a.keys() == ref.keys(), "Paired workload keys differ")
    return np.array([float(a[k][field]) - float(ref[k][field])
                     for k in sorted(a)], dtype=float)


def interval(delta, indices):
    low, high = np.quantile(delta[indices].mean(axis=1), [0.025, 0.975])
    return float(low), float(high)


def save_figure(fig, target):
    fig.tight_layout()
    fig.savefig(target, bbox_inches="tight")
    plt.close(fig)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    inputs = [RQ1 / "by_subset_size.csv", RQ1 / "by_algorithm_size.csv",
              RQ0 / "summary.csv", RQ0 / "by_workload.csv"]
    stop_summary, stop_rows, merge_summary, merge_rows = map(read_csv, inputs)

    stop = {}
    stop_work = {}
    for budget in BUDGETS:
        for m in SIZES:
            methods = ("F", "G", "L", "H") if budget == B else ("F", "G")
            for method in methods:
                key = budget, m, method
                filters = dict(merger="uniform", budget=budget, epsilon="0.005",
                               subset_size=m, method=method)
                work = select_workloads(stop_rows, filters, m, str(key))
                stop_work[key] = work
                stop[key] = combine(work)
                compare_summary(stop_summary, filters, stop[key], str(key))
                if method == "F":
                    need(math.isclose(stop[key]["shots"], budget, abs_tol=1e-8),
                         f"Fixed budget mismatch: {key}")

    merge, merge_work = {}, {}
    for allocation in ("equal", "unequal"):
        for m in SIZES:
            for policy in ("uniform", "pool"):
                key = allocation, m, policy
                filters = dict(allocation=allocation, subset_size=m, budget=B, policy=policy)
                work = select_workloads(merge_rows, filters, m, str(key))
                merge_work[key] = work
                merge[key] = combine(work)
                compare_summary(merge_summary, filters, merge[key], str(key))

    # All comparisons share the same 88 algorithm-size clusters.
    keys = sorted(stop_work[(B, 4, "F")])
    need(all(sorted(v) == keys for v in [*stop_work.values(), *merge_work.values()]),
         "Inconsistent workload population")
    indices = np.random.default_rng(BOOT_SEED).integers(0, len(keys), (NBOOT, len(keys)))

    table1, table2, table3, figure2, figure3, figure4, intervals, workload_effects = (
        [] for _ in range(8)
    )

    def contrast(label, budget, m, a, ref, field="mean_ideal_tvd"):
        delta = paired(a, ref, field)
        low, high = interval(delta, indices)
        row = dict(comparison=label, budget=budget, qpus=m, metric=field,
                   n_workloads=len(delta), mean_difference=float(delta.mean()),
                   ci_low=low, ci_high=high)
        intervals.append(row)
        for (algorithm, qubits), value in zip(keys, delta):
            workload_effects.append(dict(comparison=label, budget=budget, qpus=m,
                                         metric=field, algorithm=algorithm, qubits=qubits,
                                         difference=float(value)))
        return row

    for budget in BUDGETS:
        for m in SIZES:
            f, g = (stop[(budget, m, method)] for method in ("F", "G"))
            delta = g["tvd"] - f["tvd"]
            row = dict(budget=budget, qpus=m, mean_global_shots=g["shots"],
                       saved_pct=savings(g["shots"], f["shots"]),
                       fixed_tvd=f["tvd"], global_tvd=g["tvd"],
                       delta_tvd=delta, relative_tvd_pct=rel(g["tvd"], f["tvd"]))
            figure2.append(row)
            contrast("G-F", budget, m, stop_work[(budget, m, "G")],
                     stop_work[(budget, m, "F")])
            if m == 4:
                table1.append({k: v for k, v in row.items() if k != "qpus"})

    for m in SIZES:
        f, g, l, h = (stop[(B, m, method)] for method in ("F", "G", "L", "H"))
        row = {"qpus": m}
        for name, ref in (("L", l), ("H", h)):
            row.update({f"G_vs_{name}_shots_saved": ref["shots"] - g["shots"],
                        f"G_vs_{name}_saved_pct": savings(g["shots"], ref["shots"]),
                        f"G_vs_{name}_delta_tvd": g["tvd"] - ref["tvd"],
                        f"G_vs_{name}_relative_tvd_pct": rel(g["tvd"], ref["tvd"])})
            for field in ("mean_ideal_tvd", "mean_shots"):
                contrast(f"G-{name}", B, m, stop_work[(B, m, "G")],
                         stop_work[(B, m, name)], field)
        table2.append(row)
        for method, a in (("L", l), ("G", g), ("H", h)):
            figure3.append(dict(qpus=m, method=method, mean_shots=a["shots"],
                                saved_pct=savings(a["shots"], f["shots"]),
                                mean_tvd=a["tvd"],
                                relative_tvd_pct=rel(a["tvd"], f["tvd"])))

        u, p = (merge[("unequal", m, policy)] for policy in ("uniform", "pool"))
        a, ref = (merge_work[("unequal", m, policy)] for policy in ("pool", "uniform"))
        d = paired(a, ref, "mean_ideal_tvd")
        row = dict(qpus=m, uniform_tvd=u["tvd"], pooled_tvd=p["tvd"],
                   delta_tvd=p["tvd"] - u["tvd"], relative_tvd_pct=rel(p["tvd"], u["tvd"]))
        table3.append(row)
        ci = contrast("pool-uniform (unequal)", B, m, a, ref)
        figure4.append(dict(**row, ci_low=ci["ci_low"], ci_high=ci["ci_high"],
                            worsened_workloads=int((d > 0).sum()),
                            improved_workloads=int((d < 0).sum())))
        contrast("pool-uniform (equal)", B, m, merge_work[("equal", m, "pool")],
                 merge_work[("equal", m, "uniform")])

    # The manuscript values are assertions, not input to the calculations.
    expected1 = [
        (8856, 11.4, .325727, .325756, .000028, .009),
        (15061, 24.7, .312556, .312759, .000202, .065),
        (24266, 39.3, .304269, .304989, .000720, .237),
        (30831, 48.6, .301053, .302074, .001021, .339),
        (35616, 55.5, .299230, .300554, .001324, .442),
        (38900, 61.1, .298118, .299741, .001623, .544),
    ]
    expected2 = [
        (2131, 9.5, .000671, .218, -476, -2.4, .000012, .004),
        (3222, 12.5, .000638, .209, -552, -2.5, .000026, .009),
        (3919, 13.9, .000566, .186, -666, -2.8, .000022, .007),
        (4358, 14.6, .000504, .166, -734, -3.0, .000023, .008),
        (4579, 14.7, .000443, .146, -728, -2.8, .000028, .009),
        (4716, 14.6, .000402, .133, -664, -2.5, .000032, .010),
        (4773, 14.4, .000350, .116, -586, -2.1, .000024, .008),
    ]
    expected3 = [
        (.306400, .306062, -.000337, -.110),
        (.305944, .304886, -.001058, -.346),
        (.305798, .303877, -.001921, -.628),
        (.305798, .303298, -.002500, -.818),
        (.305848, .303045, -.002803, -.916),
        (.305921, .302364, -.003557, -1.163),
        (.305944, .302459, -.003486, -1.139),
    ]
    for label, rows, expected, precision in (
        ("table1", table1, expected1, (0, 1, 6, 6, 6, 3)),
        ("table2", table2, expected2, (0, 1, 6, 3, 0, 1, 6, 3)),
        ("table3", table3, expected3, (6, 6, 6, 3)),
    ):
        for row, values in zip(rows, expected):
            for (field, actual), target, digits in zip(list(row.items())[1:], values, precision):
                check(actual, target, digits, f"{label} {list(row.values())[0]} {field}")
    need(figure4[2]["worsened_workloads"] == 31, "Expected 31/88 worsened four-QPU workloads")

    counts = dict(RQ1=sum(stop[(b, m, method)]["n"] for b in BUDGETS
                          for m in SIZES for method in ("F", "G")),
                  RQ2=sum(stop[(B, m, method)]["n"] for m in SIZES for method in ("L", "H")),
                  RQ3=sum(merge[("unequal", m, policy)]["n"]
                          for m in SIZES for policy in ("uniform", "pool")),
                  supplementary_equal=sum(merge[("equal", m, policy)]["n"]
                                          for m in SIZES for policy in ("uniform", "pool")))
    need(counts == dict(RQ1=3912480, RQ2=652080, RQ3=652080,
                        supplementary_equal=652080), f"Evaluation count mismatch: {counts}")
    counts["main_total"] = counts["RQ1"] + counts["RQ2"] + counts["RQ3"]
    counts["including_supplementary"] = counts["main_total"] + counts["supplementary_equal"]

    for name, rows in (("table1", table1), ("table2", table2), ("table3", table3),
                       ("figure2_data", figure2), ("figure3_data", figure3),
                       ("figure4_data", figure4), ("bootstrap_intervals", intervals),
                       ("workload_effects", workload_effects)):
        write_csv(out / f"{name}.csv", rows)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for m in SIZES:
        a = [r for r in figure2 if r["qpus"] == m]
        for ax, field in zip(axes, ("saved_pct", "relative_tvd_pct")):
            ax.plot([r["budget"] / 1000 for r in a], [r[field] for r in a],
                    marker="o", label=str(m))
    for ax, ylabel in zip(axes, ("Shots saved (%)", "Relative TVD change (%)")):
        ax.axvline(40, linestyle=":", color="0.5")
        ax.set(xlabel="Total shot cap (k)", ylabel=ylabel, xticks=[b/1000 for b in BUDGETS])
    axes[1].legend(title="QPUs", ncol=2)
    save_figure(fig, out / "figure2.pdf")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    for i, method in enumerate(("L", "G", "H")):
        a = [r for r in figure3 if r["method"] == method]
        for ax, field in zip(axes, ("saved_pct", "relative_tvd_pct")):
            ax.bar(np.array(SIZES) + (i-1)*.25, [r[field] for r in a], width=.24,
                   label={"L":"Local", "G":"Global", "H":"Hierarchical"}[method])
    for ax, ylabel in zip(axes, ("Shots saved vs. fixed (%)", "Relative TVD change (%)")):
        ax.set(xlabel="Number of QPUs", ylabel=ylabel, xticks=SIZES)
    axes[1].legend()
    save_figure(fig, out / "figure3.pdf")

    fig, ax = plt.subplots(figsize=(6, 4))
    means = np.array([r["delta_tvd"] for r in figure4]) * 1000
    lows = np.array([r["ci_low"] for r in figure4]) * 1000
    highs = np.array([r["ci_high"] for r in figure4]) * 1000
    ax.hlines(SIZES, lows, highs)
    ax.plot(means, SIZES, "o")
    ax.axvline(0, linestyle=":", color="0.5")
    ax.set(xlabel="Pooled minus uniform TVD (×10⁻³)", ylabel="Number of QPUs", yticks=SIZES)
    ax.invert_yaxis()
    save_figure(fig, out / "figure4.pdf")

    report = dict(status="passed", verified_table_rows=20, four_qpu_worsened_workloads=31,
                  workload_count=len(keys), evaluation_counts=counts,
                  bootstrap=dict(seed=BOOT_SEED, resamples=NBOOT, cluster="algorithm-size",
                                 note="Recomputed intervals; exact original seed/order not asserted."),
                  input_sha256={str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in inputs})
    (out / "verification.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"OK: verified 20 table rows and 31/88 workload claim; outputs in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "outputs/paper")
    run(parser.parse_args().output_dir)
