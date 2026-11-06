#!/usr/bin/env python3
"""Descriptive membership summaries from existing DSS aggregate CSVs.

No simulations, oracle selection, causal effects, or confidence intervals.
Published subsets overlap: do not count them as independent workloads.
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path


def rows(path):
    with Path(path).open(newline="", encoding="utf-8") as source:
        yield from csv.DictReader(source)


def edge_summary(path, *, split="test", merger="consensus_frozen", budget=40000,
                 epsilon=0.005, methods=("F", "G", "H")):
    output = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    for row in rows(path):
        if (row["split"] != split or row["merger"] != merger
                or int(row["budget"]) != budget
                or float(row["epsilon"]) != epsilon
                or row["method"] not in methods):
            continue
        n = float(row["n"])
        if n <= 0:
            continue
        size, qpu, method = int(row["source_size"]), row["added_qpu"], row["method"]
        for key in ((size, qpu, method), ("ALL", qpu, method)):
            values = output[key]
            values[0] += n
            values[1] += n * float(row["mean_ideal_tvd_change_on_add"])
            values[2] += n * float(row["mean_executed_shots_change_on_add"])
            values[3] += n * float(row["fraction_adding_qpu_improves_ideal_tvd"])
    return [
        dict(before_size=size, added_qpu=qpu, method=method,
             paired_edges_weighted_n=int(v[0]),
             mean_added_minus_original_ideal_tvd=v[1] / v[0],
             mean_added_minus_original_shots=v[2] / v[0],
             fraction_add_improves_ideal_tvd=v[3] / v[0])
        for (size, qpu, method), v in sorted(
            output.items(), key=lambda item: (str(item[0][0]).zfill(3),
                                               item[0][1], item[0][2]))
    ]


def rq2_membership_association(path, *, budget=40000,
                               merger="consensus_frozen",
                               lhs="DSS_HA", rhs="VAR_HA"):
    """Within-subset allocation contrasts, aggregated by backend presence."""
    observed, devices = [], set()
    for row in rows(path):
        if (int(row["budget"]) != budget or row["merger"] != merger
                or row["lhs_policy"] != lhs or row["rhs_policy"] != rhs):
            continue
        subset = frozenset(row["subset"].split("+"))
        n = float(row["n"])
        if n <= 0:
            continue
        devices.update(subset)
        observed.append((subset, n, float(row["mean_delta_tvd"])))
    combined = defaultdict(lambda: [0.0, 0.0])
    for subset, n, delta in observed:
        for qpu in devices:
            key = (len(subset), qpu, "present" if qpu in subset else "absent")
            combined[key][0] += n
            combined[key][1] += n * delta
    return [
        dict(subset_size=size, qpu=qpu, membership=presence,
             subset_observation_weighted_n=int(n),
             mean_lhs_minus_rhs_ideal_tvd=s / n)
        for (size, qpu, presence), (n, s) in sorted(combined.items())
        if n > 0
    ]


def write_csv(path, data):
    if not data:
        raise ValueError("No source rows matched the requested filters")
    with Path(path).open("w", newline="", encoding="utf-8") as out:
        writer = csv.DictWriter(out, fieldnames=list(data[0]))
        writer.writeheader()
        writer.writerows(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rq1e-edges", type=Path, required=True)
    parser.add_argument("--rq2-exact-subsets", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--split", choices=("test", "validation", "all"),
                        default="test")
    parser.add_argument("--budget", type=int, default=40000)
    parser.add_argument("--merger", default="consensus_frozen")
    parser.add_argument("--epsilon", type=float, default=0.005)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    a = edge_summary(args.rq1e_edges, split=args.split, budget=args.budget,
                     merger=args.merger, epsilon=args.epsilon)
    b = rq2_membership_association(args.rq2_exact_subsets,
                                   budget=args.budget, merger=args.merger)
    write_csv(args.output_dir / "rq1e_add_one_device_descriptive.csv", a)
    write_csv(args.output_dir / "rq2_membership_policy_association.csv", b)
    print(f"Wrote {len(a)} edge summaries; {len(b)} membership associations.")
    print("Descriptive, correlated subset observations. No causal effects or CIs.")


if __name__ == "__main__":
    main()
