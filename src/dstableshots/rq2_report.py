"""Streaming, paired RQ2 analysis; never modifies experimental observations.

The unit of inference is an algorithm/qubit-size workload (88 clusters), not
an iid draw, a subset, a detector configuration, or a duplicated merger.
"""
from __future__ import annotations

import csv
import gzip
import json
import math
import subprocess
import sys
from array import array
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .rq0_core import stable_seed
from .rq2_audit import FIELDS
from .rq2_core import POLICIES

RQ1_SPLIT_SEED = 20261026
SOURCE_COMMIT = "90920baa018f408725bc58b1570199b163b90a06"
BUDGETS = (10000, 20000, 40000, 60000)
SETTINGS = ((0.005, 3), (0.005, 5), (0.01, 3), (0.01, 5))
PAIRS = (
    ("DSS_HA", "static_uniform"),
    ("DSS_HA", "static_pilot"),
    ("DSS_HA", "VAR_HA"),
    ("VAR_HA", "static_uniform"),
    ("VAR_HA", "static_pilot"),
    ("static_pilot", "static_uniform"),
)
TOTAL_SHARDS = 88 * 16
TOTAL_ROWS = 52588800
TVD_BINS = 10001  # resolution 0.0001; quantile error <= 0.0001
DELTA_BINS = 20001  # signed [-1, 1]
SHOT_BINS = 1201  # exact for 50-shot multiples, through 60k


def _quantile(bins: array, q: float, offset: float, step: float):
    if bins is None:
        return ""
    total = sum(bins)
    if not total:
        return ""
    target = math.ceil(q * total)
    cumulative = 0
    for index, count in enumerate(bins):
        cumulative += count
        if cumulative >= target:
            return offset + step * index
    raise AssertionError("Quantile histogram inconsistent")


def _bin(bins: array, value: float, offset: float, scale: int):
    i = round((value - offset) * scale)
    bins[max(0, min(len(bins) - 1, i))] += 1


@dataclass
class Average:
    n: int = 0
    tvd: float = 0.0
    shots: int = 0
    early: int = 0
    target: int = 0
    tvd_hist: array = field(default_factory=lambda: array("I", [0]) * TVD_BINS)
    shots_hist: array | None = None

    def add(self, result, budget, *, stopping=False):
        shots, error, reason = result
        self.n += 1
        self.tvd += error
        self.shots += shots
        self.early += int(reason == "global_stable")
        self.target += int(error <= 0.05)
        _bin(self.tvd_hist, error, 0.0, 10000)
        if stopping:
            if self.shots_hist is None:
                self.shots_hist = array("I", [0]) * SHOT_BINS
            if shots % 50 or shots > 60000:
                raise ValueError("Invalid B shot clock")
            self.shots_hist[shots // 50] += 1
        elif shots != budget:
            raise ValueError("Experiment A violated its exact shot ceiling")

    def record(self, budget, *, stopping=False):
        if not self.n:
            raise ValueError("Empty absolute summary")
        return dict(n=self.n, mean_ideal_tvd=self.tvd / self.n,
                    median_ideal_tvd_approx=_quantile(self.tvd_hist, .5, 0, .0001),
                    p95_ideal_tvd_approx=_quantile(self.tvd_hist, .95, 0, .0001),
                    target_tvd_le_0p05_fraction=self.target / self.n,
                    mean_shots=self.shots / self.n,
                    median_shots=(_quantile(self.shots_hist, .5, 0, 50)
                                  if stopping else budget),
                    p95_shots=(_quantile(self.shots_hist, .95, 0, 50)
                               if stopping else budget),
                    saved_fraction=1 - self.shots / (self.n * budget),
                    early_stop_fraction=self.early / self.n)


@dataclass
class Contrast:
    n: int = 0
    tvd: float = 0.0
    shots: int = 0
    improved: int = 0
    regressed: int = 0
    adverse_001: int = 0
    adverse_005: int = 0
    hist: array | None = None

    def add(self, lhs, rhs, *, quantiles=False):
        dl = lhs[1] - rhs[1]
        ds = lhs[0] - rhs[0]
        self.n += 1
        self.tvd += dl
        self.shots += ds
        self.improved += int(dl < -1e-12)
        self.regressed += int(dl > 1e-12)
        self.adverse_001 += int(dl > .001)
        self.adverse_005 += int(dl > .005)
        if quantiles:
            if self.hist is None:
                self.hist = array("I", [0]) * DELTA_BINS
            _bin(self.hist, dl, -1., 10000)

    def record(self):
        if not self.n:
            raise ValueError("Empty contrast")
        return dict(n=self.n, mean_delta_tvd=self.tvd / self.n,
                    median_delta_tvd_approx=_quantile(self.hist, .5, -1., .0001),
                    p95_signed_delta_tvd_approx=_quantile(self.hist, .95, -1., .0001),
                    fraction_better_tvd=self.improved / self.n,
                    fraction_worse_tvd=self.regressed / self.n,
                    fraction_tvd_regression_gt_0001=self.adverse_001 / self.n,
                    fraction_tvd_regression_gt_0005=self.adverse_005 / self.n,
                    fraction_equal_tvd=(self.n - self.improved - self.regressed) / self.n,
                    mean_delta_shots=self.shots / self.n)


class ClusterBootstrap:
    """Paired workload-cluster bootstrap with count-weighted pooled mean."""

    def __init__(self, nboot=1200, seed=20261105):
        self.nboot = nboot
        self.rng = np.random.default_rng(seed)
        self.weights = {}

    def _weights(self, n):
        if n not in self.weights:
            self.weights[n] = self.rng.multinomial(
                n, [1. / n] * n, size=self.nboot).astype(np.float64)
        return self.weights[n]

    def intervals(self, clusters):
        n = len(clusters)
        if n < 2 or self.nboot == 0:
            return dict(n_clusters=n, delta_tvd_ci_low="", delta_tvd_ci_high="",
                        delta_shots_ci_low="", delta_shots_ci_high="")
        values = list(clusters.values())
        counts = np.array([c.n for c in values], dtype=float)
        tvds = np.array([c.tvd for c in values], dtype=float)
        shots = np.array([c.shots for c in values], dtype=float)
        w = self._weights(n)
        denom = w @ counts
        a = (w @ tvds) / denom
        b = (w @ shots) / denom
        return dict(n_clusters=n,
                    delta_tvd_ci_low=float(np.quantile(a, .025)),
                    delta_tvd_ci_high=float(np.quantile(a, .975)),
                    delta_shots_ci_low=float(np.quantile(b, .025)),
                    delta_shots_ci_high=float(np.quantile(b, .975)))


def _iter_units(source, manifest):
    """Yield one matched subset/seed/replay/merger unit at a time."""
    current = None
    policies = {}
    rows = 0
    expected_settings = set(SETTINGS)
    with gzip.open(source, "rt", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError(f"Unexpected CSV schema: {source}")
        for row in reader:
            rows += 1
            if (row["algorithm"] != manifest["algorithm"] or
                    int(row["qubits"]) != manifest["qubits"]):
                raise ValueError("Workload mismatch in observation rows")
            key = (int(row["dataset_seed"]), row["subset"], int(row["budget"]),
                   int(row["repeat"]), row["merger"])
            if current is not None and key != current:
                _validate_unit(current, policies, expected_settings)
                yield current, policies
                policies = {}
            current = key
            policy = row["policy"]
            result = (int(row["shots"]), float(row["ideal_tvd"]), row["stop_reason"])
            if not (math.isfinite(result[1]) and 0 <= result[1] <= 1):
                raise ValueError("Invalid ideal TVD")
            if row["arm"] == "A_fixed":
                if policy in policies:
                    raise ValueError("Duplicate fixed policy")
                if row["epsilon"] or row["patience"] or result[0] != key[2]:
                    raise ValueError("Invalid fixed row")
                policies[policy] = (result, {}, row["split"])
            elif row["arm"] == "B_global":
                if policy not in policies:
                    raise ValueError("B encountered without its fixed A policy")
                cfg = (float(row["epsilon"]), int(row["patience"]))
                if cfg in policies[policy][1] or cfg not in expected_settings:
                    raise ValueError("Invalid or duplicated B configuration")
                if not len(key[1].split("+")) * 200 <= result[0] <= key[2]:
                    raise ValueError("Invalid B shot count")
                policies[policy][1][cfg] = result
            else:
                raise ValueError("Invalid RQ2 experiment arm")
        if current is not None:
            _validate_unit(current, policies, expected_settings)
            yield current, policies
    if rows != manifest["observations"]:
        raise ValueError(f"Shard {source}: parsed {rows} instead of {manifest['observations']}")


def _validate_unit(key, policies, expected_settings):
    names = ("single",) if len(key[1].split("+")) == 1 else POLICIES
    if set(policies) != set(names):
        raise ValueError(f"Missing or duplicate matched policy: {key}")
    for policy, (fixed, stopping, split) in policies.items():
        if set(stopping) != expected_settings:
            raise ValueError(f"Incomplete B grid for {policy}: {key}")
        if split not in ("validation", "test"):
            raise ValueError("Unknown stored split")
        if fixed[2] != "cap":
            raise ValueError("Fixed arm must have cap reason")


def _size_split_cells(split, size):
    return (("all", "all"), ("all", str(size)),
            (split, "all"), (split, str(size)))


def _csv(path, keys, stats):
    fields = list(keys)
    entries = sorted(stats.items(), key=lambda kv: tuple(map(str, kv[0])))
    if entries:
        fields.extend(entries[0][1].keys())
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for k, record in entries:
            writer.writerow(dict(zip(keys, k)) | record)
    return len(entries)


def _check_manifest(meta, campaign, group, start, end):
    expected_id = f"{campaign}-g{group:03d}-s{start:03d}-{end:03d}"
    values = dict(run_id=expected_id, status="complete", source_commit=SOURCE_COMMIT,
                  group_index=group, subset_start=start, subset_end_exclusive=end,
                  selected_subsets=end-start, source_qpus=8,
                  source_seeds_evaluated=5, groups_evaluated=1, seed=20261029,
                  budgets=list(BUDGETS), repeats=3,
                  epsilons=[.005, .01], patience=[3, 5],
                  policies=list(POLICIES), mergers=["uniform", "consensus_frozen"])
    for k, value in values.items():
        if meta.get(k) != value:
            raise ValueError(f"{expected_id}: manifest {k} mismatch: {meta.get(k)!r}")
    policy_count = sum(1 if x < 8 else 4 for x in range(start, end))
    expected_rows = policy_count * 5 * 4 * 3 * 2 * 5
    if meta.get("observations") != expected_rows:
        raise ValueError(f"{expected_id}: wrong number of observations")


def analyze(source_root: Path, out: Path, *, campaign="rq2-exhaustive-v1",
            start_group=0, stop_group=88, subset_stop=255, allow_partial=False,
            nboot=1200, bootstrap_seed=20261105):
    """Analyze completed local RQ2 shards, with no resimulation or raw writes."""
    if not 0 <= start_group < stop_group <= 88 or not 0 < subset_stop <= 255 or nboot < 0 or (subset_stop % 16 and subset_stop != 255):
        raise ValueError("Invalid analysis range/bootstrap count")
    if not allow_partial and (start_group, stop_group, subset_stop) != (0, 88, 255):
        raise ValueError("Partial group range requires --allow-partial")
    source_root = Path(source_root)
    out = Path(out)
    if out.exists():
        raise FileExistsError(f"Output already exists, refusing overwrite: {out}")
    out.mkdir(parents=True)
    (out / "analysis_manifest.json").write_text(json.dumps(
        dict(status="incomplete", campaign=campaign, group_range=[start_group,stop_group]),
        indent=2) + "\n")

    fixed_abs = defaultdict(Average)
    fixed_pairs = defaultdict(Contrast)
    algorithm_pairs = defaultdict(Contrast)
    workload_pairs = defaultdict(Contrast)
    subset_pairs = defaultdict(Contrast)
    stopping_abs = defaultdict(Average)
    stopping_vs_fixed = defaultdict(Contrast)
    fixed_clusters = defaultdict(lambda: defaultdict(Contrast))
    algorithm_clusters = defaultdict(lambda: defaultdict(Contrast))
    stop_clusters = defaultdict(lambda: defaultdict(Contrast))
    source_groups = []
    corrections = []
    rows = 0
    units = 0

    for group in range(start_group, stop_group):
        group_manifest = None
        group_rows = 0
        for start in range(0, subset_stop, 16):
            end = min(start + 16, 255)
            run_id = f"{campaign}-g{group:03d}-s{start:03d}-{end:03d}"
            folder = source_root / run_id
            if not (folder / "audit.json").is_file():
                raise FileNotFoundError(f"Missing audited source shard: {folder}")
            meta = json.loads((folder / "manifest.json").read_text())
            _check_manifest(meta, campaign, group, start, end)
            audit = json.loads((folder / "audit.json").read_text())
            if audit.get("status") != "verified" or audit.get("observations") != meta["observations"]:
                raise ValueError(f"Missing or incompatible audit: {run_id}")
            workload = (meta["algorithm"], meta["qubits"])
            if group_manifest is None:
                group_manifest = workload
            if workload != group_manifest:
                raise ValueError(f"Group {group} contains different workloads")
            corrected_split = ("validation" if
                stable_seed(RQ1_SPLIT_SEED, *workload) % 5 == 0 else "test")
            recorded_split = ("validation" if
                stable_seed(meta["seed"], *workload) % 5 == 0 else "test")
            if start == 0 and corrected_split != recorded_split:
                corrections.append(dict(group=group, algorithm=workload[0],
                                        qubits=workload[1], stored=recorded_split,
                                        corrected=corrected_split))
            for key, policies in _iter_units(folder / "observations.csv.gz", meta):
                seed, subset, budget, repeat, merger = key
                if seed not in range(5) or budget not in BUDGETS or repeat not in range(3):
                    raise ValueError(f"Noncanonical trial key: {key}")
                m = len(subset.split("+"))
                if m < 1 or m > 8:
                    raise ValueError(f"Invalid subset: {subset}")
                for fixed, stops, stored in policies.values():
                    if stored != recorded_split:
                        raise ValueError("Mixed source split labels")
                cells = _size_split_cells(corrected_split, m)
                units += 1
                for policy, (fixed, stops, _) in policies.items():
                    for split, size in cells:
                        fixed_abs[(split, size, budget, merger, policy)].add(fixed,budget)
                        for eps, pat in SETTINGS:
                            s = stops[(eps, pat)]
                            skey = (split, size, budget, merger, eps, pat, policy)
                            stopping_abs[skey].add(s, budget, stopping=True)
                            stopping_vs_fixed[skey].add(s, fixed)
                            stop_clusters[skey][group].add(s, fixed)
                if m > 1:
                    for lhs, rhs in PAIRS:
                        l, r = policies[lhs][0], policies[rhs][0]
                        if l[0] != budget or r[0] != budget:
                            raise ValueError("Not a fixed-shot matched pair")
                        for split, size in cells:
                            pkey = (split, size, budget, merger, lhs, rhs)
                            fixed_pairs[pkey].add(l, r, quantiles=True)
                            fixed_clusters[pkey][group].add(l,r)
                        akey = (corrected_split, workload[0], budget, merger, lhs, rhs)
                        algorithm_pairs[akey].add(l,r)
                        algorithm_clusters[akey][group].add(l,r)
                        wkey = (workload[0],workload[1],budget,merger,lhs,rhs)
                        workload_pairs[wkey].add(l,r)
                        xkey = (subset,budget,merger,lhs,rhs)
                        subset_pairs[xkey].add(l,r)
            rows += meta["observations"]
            group_rows += meta["observations"]
        if subset_stop == 255 and group_rows != 597600:
            raise ValueError(f"Group {group}: expected 597600 rows, got {group_rows}")
        source_groups.append(dict(group=group,algorithm=group_manifest[0],
                                  qubits=group_manifest[1],split=corrected_split,
                                  observations=group_rows))
        print(f"Analyzed group {group+1}/88: {group_manifest[0]}/{group_manifest[1]}, "
              f"{rows:,} observations total", flush=True)

    if not allow_partial:
        # Number of match units: 88 * 5 seeds * 4 budgets * 3 repeats *
        # 255 subsets * 2 mergers, independent of policy count.
        expected_units = 88 * 5 * 4 * 3 * 255 * 2
        if rows != TOTAL_ROWS or units != expected_units:
            raise ValueError(f"Full design incomplete: {rows} observations, {units} units")

    bootstrap = ClusterBootstrap(nboot, bootstrap_seed)
    fixed_stats = {}
    for k, v in fixed_pairs.items():
        fixed_stats[k] = v.record() | bootstrap.intervals(fixed_clusters[k])
    algorithm_stats = {}
    for k, v in algorithm_pairs.items():
        algorithm_stats[k] = v.record() | bootstrap.intervals(algorithm_clusters[k])
    stop_stats = {}
    for k, v in stopping_vs_fixed.items():
        stop_stats[k] = v.record() | bootstrap.intervals(stop_clusters[k])

    files = {}
    files["fixed_policy_summary.csv"] = _csv(out/"fixed_policy_summary.csv",
        ("split", "subset_size", "budget", "merger", "policy"),
        {k:v.record(k[2]) for k,v in fixed_abs.items()})
    files["fixed_paired_effects.csv"] = _csv(out/"fixed_paired_effects.csv",
        ("split", "subset_size", "budget", "merger", "lhs_policy", "rhs_policy"), fixed_stats)
    files["fixed_by_algorithm.csv"] = _csv(out/"fixed_by_algorithm.csv",
        ("split", "algorithm", "budget", "merger", "lhs_policy", "rhs_policy"), algorithm_stats)
    files["fixed_by_workload.csv"] = _csv(out/"fixed_by_workload.csv",
        ("algorithm", "qubits", "budget", "merger", "lhs_policy", "rhs_policy"),
        {k:v.record() for k,v in workload_pairs.items()})
    files["fixed_by_exact_subset.csv"] = _csv(out/"fixed_by_exact_subset.csv",
        ("subset", "budget", "merger", "lhs_policy", "rhs_policy"),
        {k:v.record() for k,v in subset_pairs.items()})
    files["stopping_frontier.csv"] = _csv(out/"stopping_frontier.csv",
        ("split", "subset_size", "budget", "merger", "epsilon", "patience", "policy"),
        {k:v.record(k[2],stopping=True) for k,v in stopping_abs.items()})
    files["stopping_vs_fixed.csv"] = _csv(out/"stopping_vs_fixed.csv",
        ("split", "subset_size", "budget", "merger", "epsilon", "patience", "policy"),
        stop_stats)
    files["workload_splits.csv"] = _csv(out/"workload_splits.csv",
        ("group", "algorithm", "qubits", "split", "observations"),
        {(x["group"],x["algorithm"],x["qubits"],x["split"],x["observations"]):{}
         for x in source_groups})
    files["corrected_split_labels.csv"] = _csv(out/"corrected_split_labels.csv",
        ("group", "algorithm", "qubits", "stored", "corrected"),
        {(x["group"],x["algorithm"],x["qubits"],x["stored"],x["corrected"]):{}
         for x in corrections})
    source_splits = {x["split"] for x in source_groups}
    version = subprocess.run(["git", "rev-parse", "HEAD"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                             text=True, check=False)
    manifest = dict(status=("partial" if allow_partial else "complete"),campaign=campaign,
        groups=len(source_groups),group_range=[start_group,stop_group],
        subset_stop=subset_stop,partial=allow_partial,
        source_root=str(source_root),observations=rows,
        paired_units=units,expected_full_observations=TOTAL_ROWS,
        source_commit=SOURCE_COMMIT, split_seed=RQ1_SPLIT_SEED,
        analysis_code_commit=(version.stdout.strip() if version.returncode == 0 else None),
        python_version=sys.version.split()[0], numpy_version=np.__version__,
        corrected_workload_labels=len(corrections),
        observed_splits=sorted(source_splits),
        bootstrap=dict(cluster="algorithm+qubits",draws=nboot,seed=bootstrap_seed,
                       method="cluster resampling, count-weighted pooled estimate",
                       interval="unadjusted 2.5th to 97.5th percentiles"),
        quantiles="histogram estimates to 0.0001 TVD; shot quantiles exact to 50 shots",
        files=files,notes=[
            "Exploratory conditional-iid replay, not chronological QPU data",
            "Fixed A comparisons are shot matched; B-vs-fixed is same-policy cost/fidelity",
            "Within-subset two-QPU mergers are redundant: never treat as independent",
            "Cluster bootstrap does not correct post-hoc multiplicity",
            "Stored split labels were corrected using RQ1 algorithm-size seed"],
    )
    (out/"analysis_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    _write_report(out, manifest, fixed_stats)
    return manifest


def _write_report(out, manifest, fixed_stats):
    rows = []
    for merger in ("uniform", "consensus_frozen"):
        for budget in BUDGETS:
            for rhs in ("static_uniform", "static_pilot", "VAR_HA"):
                key = ("all", "all", budget, merger, "DSS_HA", rhs)
                if key not in fixed_stats:
                    continue
                d = fixed_stats[key]
                ci = (f"[{d['delta_tvd_ci_low']:+.6g}, {d['delta_tvd_ci_high']:+.6g}]"
                      if d["delta_tvd_ci_low"] != "" else "n/a")
                rows.append(f"| {merger} | {budget:,} | DSS_HA - {rhs} | "
                            f"{d['mean_delta_tvd']:+.6g} | {ci} | {d['n']:,} |")
    text = """# RQ2 exhaustive analysis — descriptive and exploratory

**Analysis status:** consult `analysis_manifest.json` (`complete` or `partial`). See it for provenance,
coverage and the deterministic workload-cluster bootstrap configuration.
The raw observations are not altered by this analysis.

**Primary outcome:** paired `ideal_tvd(lhs) - ideal_tvd(rhs)` from Experiment A,
where both schedulers execute **exactly the same total shot ceiling**.
Negative numbers favor the first scheduler. Intervals are unadjusted 95%
workload-cluster bootstrap percentile intervals, **not** confirmatory findings
or multiplicity-adjusted discoveries. Only multi-QPU subsets enter contrasts.
The `all` subset-size category pools 247 distinct size-2-to-8 subsets per
workload; correlated and overlapping subsets are clustered by workload.

## Predeclared DSS-HA contrasts (Experiment A; all workload groups)

| Merger | Budget | Contrast | Mean signed TVD | 95% cluster CI | N matched replay units |
|---|---:|---|---:|---|---:|
""" + "\n".join(rows) + "\n\n"
    text += """## Interpreting the output files

- `fixed_policy_summary.csv`: A policy-level ideal TVD and target attainment.
- `fixed_paired_effects.csv`: primary and secondary matched-A differences by
  split, subset size, budget, merger, with signed p95-tail approximations.
- `fixed_by_algorithm.csv`, `fixed_by_workload.csv`, `fixed_by_exact_subset.csv`:
  exploratory family, workload and exact-backend membership heterogeneity.
- `stopping_frontier.csv`: B actual-shot and ideal-TVD distributions, separate
  for each epsilon/patience detector and policy. These points are **not**
  equal-cost outcomes across policies.
- `stopping_vs_fixed.csv`: within-policy, same-trajectory B-minus-A paired
  TVD and shot differences; a negative shot delta is a saving, not by itself
  evidence of higher allocation quality.
- `workload_splits.csv` and `corrected_split_labels.csv`: reconstruct the
  original RQ1 `20261026` split. Source CSV split labels were generated by
  RQ2's separate `20261029` seed and should not be used in stratification.

## Limits

The source archive contains aggregate counts, not chronological measurement
streams. All streams are deterministic conditional iid synthetic replay.
No inference about live hardware drift, latency, provider costs or deployed
controller fidelity follows. The data were explored across prior RQ0/RQ1
studies. Even workload-cluster intervals do not make RQ2 an independent
confirmatory holdout. Avoid treating size-2 uniform and frozen-consensus
mergers as two independent replications (they are algebraically identical).
TVD histograms discretize to 0.0001; signed quantile approximation error
is at most 0.00005 under nearest-bin rounding; mean values are undiscretized.

**Before publishing a scientific conclusion:** inspect sign, uncertainty,
per-workload and subset heterogeneity, multiplicity, and worst regression
regimes. The report is generated from local analysis; commit its compact
outputs explicitly to `main` only after checking them.
"""
    (out/"REPORT.md").write_text(text)
