"""Streaming, read-only RQ0 v2 exact-backend composition analyses.

These outputs describe observed subset configurations, not a causal effect
of adding a device or a deployable oracle for selecting a 'best' subset.
"""
from __future__ import annotations

import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path

BASE = ("split", "subset_size", "subset", "allocation", "budget", "policy")
BREAKDOWNS = {
    "by_exact_subset": BASE,
    "by_exact_subset_algorithm": ("algorithm", *BASE),
    "by_exact_subset_qubits": ("qubits", *BASE),
    "by_exact_subset_workload": ("algorithm", "qubits", *BASE),
}
FIELDS = ("n", "mean_ideal_tvd", "fraction_tvd_le_0p05")


def aggregate_exact_subset(raw_path: Path):
    stats = {name: defaultdict(lambda: [0, 0.0, 0])
             for name in BREAKDOWNS}
    read_rows = 0
    seen_subsets = set()
    groups = set()
    with gzip.open(raw_path, "rt", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            read_rows += 1
            if int(row["subset_size"]) > 1:
                seen_subsets.add(row["subset"])
            groups.add((row["algorithm"], row["qubits"]))
            value = float(row["ideal_tvd"])
            for name, columns in BREAKDOWNS.items():
                key = tuple(row[col] for col in columns)
                rec = stats[name][key]
                rec[0] += 1
                rec[1] += value
                rec[2] += int(value <= 0.05)
    return stats, {
        "observations": read_rows,
        "distributed_subsets": len(seen_subsets),
        "groups": len(groups),
    }


def analyze_exhaustive(raw_path: Path, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((raw_path.parent / "manifest.json").read_text())
    if manifest.get("study") != "v2":
        raise ValueError("Exhaustive analysis is restricted to RQ0 v2")
    stats, coverage = aggregate_exact_subset(raw_path)
    if not manifest["partial"] and (
            coverage["observations"] != 15713280
            or coverage["distributed_subsets"] != 247
            or coverage["groups"] != 88):
        raise ValueError(f"Full RQ0 v2 coverage failed: {coverage}")
    for filename, columns in BREAKDOWNS.items():
        # Keep the complete algorithm-size-subset interaction table compressed.
        compressed = filename == "by_exact_subset_workload"
        output = out_dir / (f"{filename}.csv.gz" if compressed
                            else f"{filename}.csv")
        opener = gzip.open if compressed else open
        with opener(output, "wt", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=[*columns, *FIELDS])
            writer.writeheader()
            for key, (count, tvd_sum, succeeded) in sorted(stats[filename].items()):
                writer.writerow(dict(zip([*columns, *FIELDS], [
                    *key, count, tvd_sum / count, succeeded / count])))
    (out_dir / "exhaustive_coverage.json").write_text(
        json.dumps({"study": "RQ0 v2", **coverage,
                    "partial": bool(manifest["partial"]),
                    "source": manifest.get("dataset_archive_commit"),
                    "note": "overlapping subsets are correlated; descriptive only"},
                   indent=2) + "\n", encoding="utf-8")
    with (out_dir / "REPORT.md").open("a", encoding="utf-8") as report:
        report.write(
            "\n## Exhaustive 247-subset extension (RQ0 v2)\n\n"
            "- All eight simulated noisy devices, all 247 subsets of sizes 2–8, "
            "all 88 algorithm/size workloads, five source seeds, six total "
            "shot budgets and both allocation regimes are required for complete coverage.\n"
            f"- Actual coverage: {coverage['distributed_subsets']} multi-QPU subsets, "
            f"{coverage['groups']} workload groups, {coverage['observations']} policy rows.\n"
            "- Additional composition files: `by_exact_subset.csv`, "
            "`by_exact_subset_algorithm.csv`, `by_exact_subset_qubits.csv`, "
            "and `by_exact_subset_workload.csv.gz`. "
            "These report mean absolute ideal TVD and TVD<=0.05 frequency at "
            "fixed total shots; they do not constitute a deployable best-subset selector.\n"
            "- Exploratory extension of previously inspected source workloads. "
            "No independent confirmation, no physical QPU inference.\n"
            "- Interpret trends for M=2..8 jointly with absolute shot budgets, "
            "consensus tail risk and exact backend membership.\n"
        )
