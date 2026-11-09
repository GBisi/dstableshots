"""Workload-cluster analysis for the read-only RQ2 stopping equal-cost diagnostic."""
from __future__ import annotations

import csv
import gzip
import json
from array import array
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .rq0_core import stable_seed
from .rq2_matched_full_score import (
    ROWS_PER_GROUP, TOTAL_GROUPS, UNIFORM_PER_GROUP, SOURCE_SPLIT_SEED,
    verified_group,
)

STAT_FIELDS = (
    "n", "mean_delta_tvd", "p95_signed_delta_tvd", "mean_shots",
    "shot_savings_fraction", "mean_policy_ideal_tvd",
    "mean_uniform_same_shots_ideal_tvd", "fraction_better_tvd",
    "fraction_worse_tvd", "within_relative_1pct_all",
    "within_relative_5pct_all", "early_stop_fraction",
    "within_relative_1pct_early", "within_relative_5pct_early",
)
CI_FIELDS = ("n_clusters", "delta_ci_low", "delta_ci_high",
             "within5_ci_low", "within5_ci_high")


@dataclass
class Cell:
    n: int = 0
    sum_delta: float = 0.0
    sum_shots: float = 0.0
    sum_policy: float = 0.0
    sum_ref: float = 0.0
    improved: int = 0
    worsened: int = 0
    pass1: int = 0
    pass5: int = 0
    early: int = 0
    early_pass1: int = 0
    early_pass5: int = 0
    tail: array = field(default_factory=lambda: array("f"))

    def add(self, row, keep_tail=False):
        d = float(row["signed_allocation_delta_tvd"])
        n = int(row["shots"])
        early = int(row["stopped_early"])
        p1 = int(row["within_relative_1pct"])
        p5 = int(row["within_relative_5pct"])
        self.n += 1
        self.sum_delta += d
        self.sum_shots += n
        self.sum_policy += float(row["policy_ideal_tvd"])
        self.sum_ref += float(row["uniform_same_shots_ideal_tvd"])
        self.improved += int(d < -1e-11)
        self.worsened += int(d > 1e-11)
        self.pass1 += p1
        self.pass5 += p5
        self.early += early
        self.early_pass1 += early * p1
        self.early_pass5 += early * p5
        if keep_tail:
            self.tail.append(d)

    def record(self, cap):
        if not self.n:
            raise ValueError("Empty summary cell")
        distribution = np.frombuffer(self.tail, dtype=np.float32)
        return dict(
            n=self.n,
            mean_delta_tvd=self.sum_delta/self.n,
            p95_signed_delta_tvd=(
                float(np.quantile(distribution, .95)) if len(distribution) else ""),
            mean_shots=self.sum_shots/self.n,
            shot_savings_fraction=1-self.sum_shots/(cap*self.n),
            mean_policy_ideal_tvd=self.sum_policy/self.n,
            mean_uniform_same_shots_ideal_tvd=self.sum_ref/self.n,
            fraction_better_tvd=self.improved/self.n,
            fraction_worse_tvd=self.worsened/self.n,
            within_relative_1pct_all=self.pass1/self.n,
            within_relative_5pct_all=self.pass5/self.n,
            early_stop_fraction=self.early/self.n,
            within_relative_1pct_early=(
                self.early_pass1/self.early if self.early else ""),
            within_relative_5pct_early=(
                self.early_pass5/self.early if self.early else ""),
        )


def bootstrap(groups, key, *, draws=1200, seed=20261109):
    """Resample algorithm-size workloads, preserving all nested subset pairing."""
    if len(groups) < 2 or draws < 1:
        return dict(zip(CI_FIELDS, (len(groups), "", "", "", "")))
    matrix = np.array(
        [[cell.sum_delta, cell.pass5, cell.n] for cell in groups], dtype=float)
    random = np.random.default_rng(stable_seed("rq2b-cost", seed, *key))
    samples = random.integers(0, len(groups), size=(draws, len(groups)))
    rep = matrix[samples].sum(axis=1)
    delta_low, delta_high = np.quantile(rep[:,0]/rep[:,2], [.025,.975])
    pass_low, pass_high = np.quantile(rep[:,1]/rep[:,2], [.025,.975])
    return dict(n_clusters=len(groups), delta_ci_low=float(delta_low),
                delta_ci_high=float(delta_high),
                within5_ci_low=float(pass_low), within5_ci_high=float(pass_high))


def emit_csv(path, dimensions, items, cap, clusters=None, draws=1200):
    columns = (*dimensions, *STAT_FIELDS, *(CI_FIELDS if clusters is not None else ()))
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        for key, cell in sorted(items.items()):
            row = dict(zip(dimensions,key)) | cell.record(cap)
            if clusters is not None:
                row.update(bootstrap(list(clusters[key].values()),key,draws=draws))
            writer.writerow(row)
    return len(items)


def summarize(groups_dir: Path, report_dir: Path, *, start=0, stop=88,
              config=None, draws=1200):
    """Reproduce compact reports from atomic scored groups, no new simulation."""
    config = config or dict(budget=40000, epsilon=.005, patience=3)
    if not 0 <= start < stop <= TOTAL_GROUPS:
        raise ValueError("Invalid workload interval")
    if report_dir.exists():
        raise FileExistsError(f"Analysis output already exists: {report_dir}")
    report_dir.mkdir(parents=True)
    size = defaultdict(Cell)
    size_clusters = defaultdict(lambda:defaultdict(Cell))
    family = defaultdict(Cell)
    family_clusters = defaultdict(lambda:defaultdict(Cell))
    exact = defaultdict(Cell)
    workload = defaultdict(Cell)
    source_groups = []
    scored_hashes = {}
    rows_total = 0
    checks_total = 0
    for gi in range(start, stop):
        metadata = verified_group(groups_dir,gi,config)
        if metadata is None:
            raise ValueError(f"Missing scored workload {gi:03d}")
        seen = 0
        with gzip.open(groups_dir/f"g{gi:03d}.csv.gz","rt",newline="",
                       encoding="utf-8") as stream:
            for row in csv.DictReader(stream):
                if (int(row["group_index"]) != gi or
                    (row["algorithm"],int(row["qubits"])) !=
                    (metadata["algorithm"],metadata["qubits"]) or
                    row["split_corrected"] != metadata["split_corrected"] or
                    int(row["budget"]) != config["budget"] or
                    float(row["epsilon"]) != config["epsilon"] or
                    int(row["patience"]) != config["patience"]):
                    raise ValueError(f"Source-scored cell inconsistent with group {gi}")
                size_qpu = str(row["subset_qpus"])
                if size_qpu not in ("2","3","4","5","6","7","8"):
                    raise ValueError("Invalid distributed subset size")
                splits = ("all",row["split_corrected"])
                for split in splits:
                    for m in ("all",size_qpu):
                        key = (split,m,row["merger"],row["policy"])
                        size[key].add(row,keep_tail=True)
                        size_clusters[key][gi].add(row)
                    kfam = (split,row["algorithm"],row["merger"],row["policy"])
                    family[kfam].add(row,keep_tail=True)
                    family_clusters[kfam][gi].add(row)
                    exact[(split,row["subset"],row["merger"],row["policy"])].add(row)
                workload[(row["algorithm"],str(row["qubits"]),size_qpu,
                          row["merger"],row["policy"])].add(row)
                seen += 1
        if seen != ROWS_PER_GROUP:
            raise ValueError(f"Group {gi} scored rows {seen} != {ROWS_PER_GROUP}")
        rows_total += seen
        scored_hashes[f"g{gi:03d}"]=metadata["sha256"]
        checks_total += metadata["uniform_checks"]
        source_groups.append(dict(group_index=gi,algorithm=metadata["algorithm"],
                                  qubits=metadata["qubits"],
                                  split=metadata["split_corrected"]))
        print(f"Summarized {gi+1}/{stop}: {metadata['algorithm']}/{metadata['qubits']} "
              f"({rows_total:,} matched B rows)", flush=True)
    if rows_total != (stop-start)*ROWS_PER_GROUP or checks_total != (stop-start)*UNIFORM_PER_GROUP:
        raise ValueError("Incomplete equal-shot reconstruction")
    cap = config["budget"]
    files = {}
    files["by_subset_size.csv"] = emit_csv(
        report_dir/"by_subset_size.csv",
        ("split","subset_size","merger","policy"),size,cap,
        size_clusters,draws)
    files["by_algorithm.csv"] = emit_csv(
        report_dir/"by_algorithm.csv",
        ("split","algorithm","merger","policy"),family,cap,
        family_clusters,draws)
    files["by_exact_subset.csv"] = emit_csv(
        report_dir/"by_exact_subset.csv",
        ("split","subset","merger","policy"),exact,cap)
    files["by_workload.csv"] = emit_csv(
        report_dir/"by_workload.csv",
        ("algorithm","qubits","subset_size","merger","policy"),workload,cap)
    with (report_dir/"workload_splits.csv").open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=("group_index","algorithm","qubits","split"))
        writer.writeheader()
        writer.writerows(source_groups)
    full = start==0 and stop==TOTAL_GROUPS
    report_lines = [
        "# RQ2 stopping: equal-executed-shot allocation comparison",
        "",
        f"Coverage: {stop-start} algorithm/qubit-size workloads; "
        f"{rows_total:,} matched B policy rows; {checks_total:,} "
        "original static-uniform self-checks.",
        "",
        "The original 52.59-million-row RQ2 experiment was **not rerun**. "
        "Each stopped policy was evaluated against a reconstructed static-uniform "
        "prefix using exactly that policy's own actual shot count N.",
        "",
        "Signed delta = policy ideal TVD at N - uniform ideal TVD at the "
        "same N (negative favors the policy). This is NOT a direct same-N "
        "DSS_HA-versus-VAR_HA comparison, because their stopping N differs.",
        "",
        "The primary evidence for direct equal-shot allocation contrasts remains "
        "original RQ2 Experiment A. This B diagnostic is post-hoc and exploratory.",
        "",
        "Report mean signed delta, 95th percentile signed delta, 1%/5% relative "
        "tolerance both overall and conditional on actual early stopping, "
        "and workload-cluster bootstrap intervals. The exact oracle distribution "
        "is an offline evaluation reference only.",
        "",
        "Two-QPU frozen consensus and uniform merging are mathematically identical "
        "and should not count as independent replications.",
        "",
        "Raw original QSimBench++ ordered shots do not exist: this is conditional "
        "IID replay from archived histograms, not hardware time-series evidence.",
        "",
        "The correction to the original 29 split-label mismatches is retained: "
        "R Q1 split seed 20261026 is used for these outputs.",
        "",
    ]
    for merge in ("uniform","consensus_frozen"):
        report_lines += [f"## {merge}: size-aggregated comparison", "",
                         "| Policy | Mean signed TVD | p95 signed TVD | Mean actual shots | Within 1% (early) | Within 5% (early) |",
                         "|---|---:|---:|---:|---:|---:|"]
        for policy in ("static_uniform","static_pilot","DSS_HA","VAR_HA"):
            cell = size.get(("all","all",merge,policy))
            if cell is None:
                continue
            val = cell.record(cap)
            report_lines.append(
                f"| {policy} | {val['mean_delta_tvd']:+.7f} | "
                f"{val['p95_signed_delta_tvd']:+.5f} | "
                f"{val['mean_shots']:.0f} | "
                f"{val['within_relative_1pct_early']:.1%} | "
                f"{val['within_relative_5pct_early']:.1%} |")
        report_lines.append("")
    (report_dir/"REPORT.md").write_text("\n".join(report_lines)+"\n")
    (report_dir/"analysis_manifest.json").write_text(json.dumps(dict(
        status="complete" if full else "partial",group_start=start,group_stop=stop,
        workload_clusters=stop-start,matched_rows=rows_total,
        uniform_self_checks=checks_total,
        expected_full_matched_rows=TOTAL_GROUPS*ROWS_PER_GROUP,
        expected_full_uniform_checks=TOTAL_GROUPS*UNIFORM_PER_GROUP,
        configuration=config,split_seed=SOURCE_SPLIT_SEED,
        bootstrap_draws=draws,bootstrap_seed=20261109,
        files=files,scored_group_sha256=scored_hashes,
        source="RQ2 v1 immutable audited local shards",
        interpretation="Exploratory and conditional IID; static uniform comparator at each policy-specific stopping cost",
    ),indent=2)+"\n")
    return dict(full=full,matched_rows=rows_total,uniform_checks=checks_total)
