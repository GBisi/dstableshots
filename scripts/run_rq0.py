#!/usr/bin/env python3
"""Run preregistered RQ0; analyze and optionally commit/push compact results."""
from __future__ import annotations
import argparse
import csv
import gzip
import itertools
import json
import multiprocessing
import resource
import shutil
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from dstableshots.rq0_core import allocate, draw_from_counts, estimate_all, stable_seed, subsets, tvd
from dstableshots.rq0_data import NOISY_BACKENDS, fixture_groups, qsimbench_groups, references_and_counts
from dstableshots.rq0_resources import ResourceMonitor

REPO = Path(__file__).resolve().parents[1]
FIELDS = ["split", "algorithm", "qubits", "dataset_seed", "subset", "subset_size",
          "allocation", "budget", "repeat", "policy", "ideal_tvd", "pooled_ideal_tvd", "weights"]

def get_args():
    p = argparse.ArgumentParser(description=__doc__)
    origin = p.add_mutually_exclusive_group(required=True)
    origin.add_argument("--dataset", type=Path, help="Restored QSimBench++ dataset directory")
    origin.add_argument("--fixture", type=Path, help="ONLY for synthetic smoke testing")
    p.add_argument("--run-id", required=True, help="Unique immutable run directory")
    p.add_argument("--study", choices=("v1", "v2"), default="v1",
                   help="Frozen protocol; v2 covers all 247 subsets and six budgets")
    p.add_argument("--budgets", default="2000,10000,40000")
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--workers", type=int, default=1, help="CPU worker processes; start with 4 on a shared DGX")
    p.add_argument("--monitor-interval", type=float, default=2.0, help="CPU/RAM sampling interval in seconds")
    p.add_argument("--min-subset", type=int, default=2)
    p.add_argument("--max-subset", type=int, default=4)
    p.add_argument("--max-groups", type=int, help="SMOKE ONLY")
    p.add_argument("--group-index", type=int, default=None,
                   help="Execute exactly one algorithm-size group for the resumable campaign")
    p.add_argument("--defer-publish", action="store_true",
                   help="Defer Git publication to campaign controller with percent-prefixed commits")
    p.add_argument("--max-subsets", type=int, help="SMOKE ONLY")
    p.add_argument("--lambda-consensus", type=float, default=5.0)
    p.add_argument("--shrinkage", type=float, default=0.5)
    p.add_argument("--random-seed", type=int, default=20261026)
    p.add_argument("--split-seed", type=int, default=20261026)
    p.add_argument("--publish", action="store_true", help="Commit/push compact results via authenticated git")
    p.add_argument("--skip-circuit-check", action="store_true", help="Not recommended")
    args = p.parse_args()
    args.budgets = sorted(set(int(s) for s in args.budgets.split(",")))
    if args.group_index is not None and not 0 <= args.group_index < 88:
        p.error("group-index must be 0..87")
    if args.group_index is not None and args.max_groups is not None:
        p.error("group-index and max-groups are mutually exclusive")
    if args.group_index is not None and not args.defer_publish:
        p.error("Group shards require --defer-publish")
    if args.defer_publish and args.publish:
        p.error("Defer publication to the campaign controller, not --publish")
    if args.workers < 1 or args.workers > 32 or args.monitor_interval <= 0:
        p.error("Choose 1..32 CPU workers and a positive monitor interval")
    if args.repeats < 1 or min(args.budgets) < args.max_subset:
        p.error("Invalid repeat count or budget")
    if not 0 <= args.shrinkage <= 1 or args.lambda_consensus < 0:
        p.error("Invalid consensus parameters")
    if not args.run_id.replace("-", "").replace("_", "").isalnum():
        p.error("run-id must contain only letters, digits, '-' and '_'")
    if args.publish and (args.fixture or args.max_groups or args.max_subsets or args.skip_circuit_check):
        p.error("Publishing is forbidden for fixtures, partial runs, or skipped circuit verification")
    frozen = {
        "v1": {"budgets": [2000, 10000, 40000], "min_subset": 2,
               "max_subset": 4, "repeats": 3},
        "v2": {"budgets": [10000, 20000, 40000, 60000, 80000, 100000],
               "min_subset": 2, "max_subset": 8, "repeats": 3},
    }
    required = frozen[args.study]
    if args.publish and (
        args.budgets != required["budgets"] or args.repeats != required["repeats"]
        or args.min_subset != required["min_subset"]
        or args.max_subset != required["max_subset"]
        or args.lambda_consensus != 5.0 or args.shrinkage != 0.5
        or args.random_seed != 20261026 or args.split_seed != 20261026
    ):
        p.error(f"--publish requires exactly frozen RQ0-{args.study} parameters")
    if args.study == "v2" and args.max_subset > 8:
        p.error("RQ0 v2 is defined on exactly eight candidate backends")
    return args

def run_group(index, group, args, target):
    """Evaluate one algorithm-size workload into a standalone gzip CSV member."""
    cpu_started = time.process_time()
    shard = target / "_parts" / f"group-{index:03d}.csv.gz"
    shard.parent.mkdir(parents=True, exist_ok=True)
    diagnostics = []
    scenarios = 0
    single_observations = 0
    groups_seen = 0
    with gzip.open(shard, "wt", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        # Each group writes CSV data only. Parent prepends the single header.
        alg, qubits = group["algorithm"], int(group["size"])
        if args.fixture:
            by_seed, exact_by_seed = group["counts"], group["exact"]
            pooled, info = group["pooled"], group["reference_info"]
        else:
            by_seed, exact_by_seed, ref = references_and_counts(
                args.dataset, group, verify_circuits=not args.skip_circuit_check)
            pooled, info = ref["pooled"], ref["info"]
        diagnostics.append({"algorithm": alg, "qubits": qubits, **info})
        groups_seen += 1
        for seed, noisy in sorted(by_seed.items()):
            exact = exact_by_seed[seed]
            if not args.fixture and set(noisy) != set(NOISY_BACKENDS):
                raise ValueError("Incomplete noisy backend set")
            available = tuple(sorted(noisy))
            if any(v.shape != exact.shape for v in noisy.values()):
                raise ValueError(f"Shape mismatch: {alg}/{qubits}/seed={seed}")
            if pooled is not None and pooled.shape != exact.shape:
                raise ValueError("Pooled-ideal reference shape mismatch")
            split = "validation" if stable_seed(args.split_seed, alg, qubits) % 5 == 0 else "test"
            for budget in args.budgets:
                for repeat in range(args.repeats):
                    for backend in available:
                        src = noisy[backend]
                        if budget > int(src.sum()):
                            raise ValueError("Single-QPU budget exceeds recorded shots")
                        rng = np.random.default_rng(stable_seed(
                            args.random_seed, alg, qubits, seed, backend, budget, repeat, "single"))
                        draw = draw_from_counts(src, budget, rng)
                        merged = draw / budget
                        writer.writerow({
                            "split": split, "algorithm": alg, "qubits": qubits,
                            "dataset_seed": seed, "subset": backend, "subset_size": 1,
                            "allocation": "single", "budget": budget, "repeat": repeat,
                            "policy": "single", "ideal_tvd": f"{tvd(merged, exact):.12g}",
                            "pooled_ideal_tvd": f"{tvd(merged, pooled):.12g}" if pooled is not None else "",
                            "weights": "1",
                        })
                        single_observations += 1
            every_subset = list(subsets(available, args.min_subset, args.max_subset))
            if args.max_subsets:
                every_subset = every_subset[:args.max_subsets]
            for names in every_subset:
                source = np.stack([noisy[x] for x in names])
                for allocation in ("equal", "unequal"):
                    for budget in args.budgets:
                        for repeat in range(args.repeats):
                            tag = (args.random_seed, alg, qubits, seed, *names, allocation, budget, repeat)
                            counts_per_qpu = allocate(budget, names, allocation, stable_seed(*tag, "split"))
                            if any(n > int(src.sum()) for n, src in zip(counts_per_qpu, source)):
                                raise ValueError("Insufficient recorded shots")
                            draws = np.stack([
                                draw_from_counts(src, int(n), np.random.default_rng(stable_seed(*tag, m)))
                                for m, src, n in zip(names, source, counts_per_qpu)
                            ])
                            estimates = estimate_all(draws, args.lambda_consensus, args.shrinkage)
                            if allocation == "equal" and np.all(counts_per_qpu == counts_per_qpu[0]):
                                if tvd(estimates["uniform"][0], estimates["pool"][0]) > 1e-12:
                                    raise AssertionError("Equal-count A and B must match")
                            if int(counts_per_qpu.sum()) != budget:
                                raise AssertionError("Shot accounting error")
                            for method, (merged, weights) in estimates.items():
                                writer.writerow({
                                    "split": split, "algorithm": alg, "qubits": qubits,
                                    "dataset_seed": seed, "subset": "+".join(names),
                                    "subset_size": len(names), "allocation": allocation,
                                    "budget": budget, "repeat": repeat, "policy": method,
                                    "ideal_tvd": f"{tvd(merged, exact):.12g}",
                                    "pooled_ideal_tvd": f"{tvd(merged, pooled):.12g}" if pooled is not None else "",
                                    "weights": ";".join(f"{w:.8g}" for w in weights),
                                })
                            scenarios += 1
    usage = resource.getrusage(resource.RUSAGE_SELF)
    return {
        "index": index, "shard": str(shard), "diagnostics": diagnostics,
        "scenarios": scenarios, "single_observations": single_observations,
        "groups_seen": groups_seen, "algorithm": group["algorithm"],
        "qubits": int(group["size"]),
        "cpu_seconds": time.process_time() - cpu_started,
        "peak_rss_mib": usage.ru_maxrss / 1024.0,
    }


def run(args):
    target = REPO / "outputs" / "rq0" / args.run_id
    published = ((target / "_local_reports") if args.defer_publish
                 else REPO / "results" / "rq0" / args.run_id)
    if target.exists() or published.exists():
        raise FileExistsError("Run ID already exists; choose a new immutable run-id")
    target.mkdir(parents=True)
    published.mkdir(parents=True)
    config = {
        "run_id": args.run_id, "utc_started": datetime.now(timezone.utc).isoformat(),
        "source": "fixture" if args.fixture else "qsimbenchplusplus_mqt_4_14_cpu",
        "source_path": str((args.fixture or args.dataset).resolve()),
        "dataset_archive_commit": "90920baa018f408725bc58b1570199b163b90a06" if args.dataset else None,
        "budgets": args.budgets, "repeats": args.repeats, "min_subset": args.min_subset,
        "max_subset": args.max_subset, "lambda_consensus": args.lambda_consensus,
        "shrinkage": args.shrinkage, "random_seed": args.random_seed, "split_seed": args.split_seed,
        "reference": "exact ideal per seed; pooled 500k secondary if equivalent",
        "cost": "total target-circuit shots across all QPUs",
        "partial": bool(args.fixture or args.max_groups or args.max_subsets),
        "workers": args.workers, "monitor_interval_seconds": args.monitor_interval,
        "circuit_check": not args.skip_circuit_check,
        "study": args.study,
        "group_index": args.group_index, "defer_publish": bool(args.defer_publish),
        "protocol": ("protocols/RQ0_exhaustive_v2.md" if args.study == "v2"
                     else "protocols/RQ0_v1.md"),
    }
    (target / "manifest.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    group_iter = fixture_groups(args.fixture) if args.fixture else qsimbench_groups(args.dataset, args.max_groups)
    if args.group_index is not None:
        group_iter = itertools.islice(group_iter, args.group_index, args.group_index + 1)
    monitor = ResourceMonitor(interval=args.monitor_interval).start()
    parent_cpu_started = time.process_time()
    completed = []

    def record(outcome):
        completed.append(outcome)
        monitor.record_worker(outcome["cpu_seconds"], outcome["peak_rss_mib"])
        print(
            f"[{len(completed)}] {outcome['algorithm']}/{outcome['qubits']}, "
            f"pooled_reference={outcome['diagnostics'][0].get('pooled_reference_available')}",
            flush=True,
        )

    try:
        if args.workers == 1:
            for index, group in enumerate(group_iter):
                record(run_group(index, group, args, target))
        else:
            # 'spawn' is safe when the monitoring thread is already running.
            with ProcessPoolExecutor(
                max_workers=args.workers,
                mp_context=multiprocessing.get_context("spawn"),
            ) as executor:
                pending = []
                for index, group in enumerate(group_iter):
                    pending.append(executor.submit(run_group, index, group, args, target))
                    if len(pending) >= args.workers * 2:
                        record(pending.pop(0).result())
                for future in pending:
                    record(future.result())
    except BaseException:
        monitor.finish(target, parent_cpu_seconds=time.process_time() - parent_cpu_started,
                       parallel_workers=args.workers)
        raise

    diagnostics = []
    scenarios = 0
    single_observations = 0
    groups_seen = 0
    for outcome in sorted(completed, key=lambda obj: obj["index"]):
        diagnostics.extend(outcome["diagnostics"])
        scenarios += outcome["scenarios"]
        single_observations += outcome["single_observations"]
        groups_seen += outcome["groups_seen"]

    # Gzip permits multiple concatenated members, preserving the single CSV header.
    combined = target / "observations.csv.gz"
    with gzip.open(combined, "wt", encoding="utf-8", newline="") as f:
        csv.writer(f).writerow(FIELDS)
    with combined.open("ab") as dest:
        for outcome in sorted(completed, key=lambda obj: obj["index"]):
            part = Path(outcome["shard"])
            with part.open("rb") as source:
                shutil.copyfileobj(source, dest)
            part.unlink()
    shutil.rmtree(target / "_parts", ignore_errors=True)
    if not scenarios:
        raise RuntimeError("No experimental scenarios produced")
    if args.publish:
        expected_groups = 8 * 11
        expected_subsets = (247 if args.study == "v2" else 154)
        expected_scenarios = expected_groups * 5 * expected_subsets * 2 * len(args.budgets) * args.repeats
        expected_single = expected_groups * 5 * 8 * len(args.budgets) * args.repeats
        if (groups_seen != expected_groups or scenarios != expected_scenarios
                or single_observations != expected_single):
            raise RuntimeError(
                f"Full-run coverage check failed: groups={groups_seen}, "
                f"scenarios={scenarios}, singles={single_observations}. "
                f"Expected {expected_groups}, {expected_scenarios}, {expected_single}. "
                "No results will be pushed.")
    (target / "reference_diagnostics.json").write_text(json.dumps(diagnostics, indent=2), encoding="utf-8")
    config.update({"utc_finished": datetime.now(timezone.utc).isoformat(),
                   "groups_evaluated": groups_seen, "scenarios": scenarios,
                   "observations": scenarios * 4 + single_observations})
    if args.defer_publish:
        config["status"] = "complete"
    (target / "manifest.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    from dstableshots.rq0_report import analyze
    if args.defer_publish:
        (published / "REPORT.md").write_text(
            "# RQ0 v2 complete computational shard\\n\\n"
            "Scientific reports are produced after full 88-group coverage.\\n")
    else:
        analyze(target, published)
    if args.study == "v2" and not args.defer_publish:
        from dstableshots.rq0_exhaustive_report import analyze_exhaustive
        analyze_exhaustive(target / "observations.csv.gz", published)
    resources = monitor.finish(
        published, parent_cpu_seconds=time.process_time() - parent_cpu_started,
        parallel_workers=args.workers,
    )
    with (published / "REPORT.md").open("a", encoding="utf-8") as report:
        report.write(
            "\n## Execution resource utilization\n\n"
            f"- Workers: {args.workers}; wall time: {resources['wall_seconds']} s.\n"
            f"- Job RSS (sampled): average {resources['job_rss_mib_avg_sampled']} MiB; "
            f"peak {resources['job_rss_mib_peak_sampled']} MiB.\n"
            f"- Job CPU utilization: average {resources['job_cpu_cores_avg_sampled']} "
            f"cores; peak sampled {resources['job_cpu_cores_peak_sampled']} cores.\n"
            f"- Host CPU busy: average {resources['host_cpu_percent_avg_sampled']}%; "
            f"peak {resources['host_cpu_percent_peak_sampled']}%.\n"
            f"- Host available RAM: minimum {resources['host_memory_available_gib_min_sampled']} GiB.\n"
            "- See resource_summary.json and resource_timeseries.csv for definitions and samples.\n"
        )
    print(f"Resources: avg CPU {resources['job_cpu_cores_avg_sampled']} cores; "
          f"peak sampled RAM {resources['job_rss_mib_peak_sampled']} MiB; "
          f"min host available {resources['host_memory_available_gib_min_sampled']} GiB.")
    print(f"Raw observations: {target / 'observations.csv.gz'}")
    print(f"Summary and report: {published}")
    if args.publish:
        publish(published)
    if args.dataset and not args.defer_publish:
        # Archival is an independent storage step, not a science-policy change.
        from dstableshots.raw_archive import archive_and_publish
        package,sha=archive_and_publish(REPO,target,"rq0",args.run_id)
        print(f"RQ0 complete raw archive pushed to main: {package} {sha}",flush=True)

def publish(path: Path):
    from dstableshots.git_publish import publish_results
    sha = publish_results(
        REPO, path,
        commit_message=f"results(rq0): publish {path.name} summary and report",
    )
    print(f"Published RQ0 results at {sha}: {path.relative_to(REPO)}")


if __name__ == "__main__":
    try:
        run(get_args())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
