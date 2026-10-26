#!/usr/bin/env python3
"""Run preregistered RQ0; analyze and optionally commit/push compact results."""
from __future__ import annotations
import argparse
import csv
import gzip
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
from dstableshots.rq0_core import allocate, draw_from_counts, estimate_all, stable_seed, subsets, tvd
from dstableshots.rq0_data import NOISY_BACKENDS, fixture_groups, qsimbench_groups, references_and_counts

REPO = Path(__file__).resolve().parents[1]
FIELDS = ["split", "algorithm", "qubits", "dataset_seed", "subset", "subset_size",
          "allocation", "budget", "repeat", "policy", "ideal_tvd", "pooled_ideal_tvd", "weights"]

def get_args():
    p = argparse.ArgumentParser(description=__doc__)
    origin = p.add_mutually_exclusive_group(required=True)
    origin.add_argument("--dataset", type=Path, help="Restored QSimBench++ dataset directory")
    origin.add_argument("--fixture", type=Path, help="ONLY for synthetic smoke testing")
    p.add_argument("--run-id", required=True, help="Unique immutable run directory")
    p.add_argument("--budgets", default="2000,10000,40000")
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--min-subset", type=int, default=2)
    p.add_argument("--max-subset", type=int, default=4)
    p.add_argument("--max-groups", type=int, help="SMOKE ONLY")
    p.add_argument("--max-subsets", type=int, help="SMOKE ONLY")
    p.add_argument("--lambda-consensus", type=float, default=5.0)
    p.add_argument("--shrinkage", type=float, default=0.5)
    p.add_argument("--random-seed", type=int, default=20261026)
    p.add_argument("--split-seed", type=int, default=20261026)
    p.add_argument("--publish", action="store_true", help="Commit/push compact results via authenticated git")
    p.add_argument("--skip-circuit-check", action="store_true", help="Not recommended")
    args = p.parse_args()
    args.budgets = sorted(set(int(s) for s in args.budgets.split(",")))
    if args.repeats < 1 or min(args.budgets) < args.max_subset:
        p.error("Invalid repeat count or budget")
    if not 0 <= args.shrinkage <= 1 or args.lambda_consensus < 0:
        p.error("Invalid consensus parameters")
    if not args.run_id.replace("-", "").replace("_", "").isalnum():
        p.error("run-id must contain only letters, digits, '-' and '_'")
    if args.publish and (args.fixture or args.max_groups or args.max_subsets or args.skip_circuit_check):
        p.error("Publishing is forbidden for fixtures, partial runs, or skipped circuit verification")
    if args.publish and (
        args.budgets != [2000, 10000, 40000] or args.repeats != 3
        or args.min_subset != 2 or args.max_subset != 4
        or args.lambda_consensus != 5.0 or args.shrinkage != 0.5
        or args.random_seed != 20261026 or args.split_seed != 20261026
    ):
        p.error("--publish requires exact RQ0-v1 parameters; register an amendment for changes")
    return args

def run(args):
    target = REPO / "outputs" / "rq0" / args.run_id
    published = REPO / "results" / "rq0" / args.run_id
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
        "circuit_check": not args.skip_circuit_check, "protocol": "protocols/RQ0_v1.md",
    }
    (target / "manifest.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    group_iter = fixture_groups(args.fixture) if args.fixture else qsimbench_groups(args.dataset, args.max_groups)
    diagnostics = []
    scenarios = 0
    single_observations = 0
    groups_seen = 0
    with gzip.open(target / "observations.csv.gz", "wt", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        for group in group_iter:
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
            print(f"[{groups_seen}] {alg}/{qubits}, pooled_reference={pooled is not None}", flush=True)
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
    if not scenarios:
        raise RuntimeError("No experimental scenarios produced")
    if args.publish:
        expected_groups = 8 * 11
        expected_scenarios = expected_groups * 5 * 154 * 2 * len(args.budgets) * args.repeats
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
    (target / "manifest.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    from dstableshots.rq0_report import analyze
    analyze(target, published)
    print(f"Raw observations: {target / 'observations.csv.gz'}")
    print(f"Summary and report: {published}")
    if args.publish:
        publish(published)

def publish(path: Path):
    rel = path.relative_to(REPO).as_posix()
    def git(*args):
        return subprocess.run(["git", *args], cwd=REPO, check=True,
                              capture_output=True, text=True).stdout.strip()
    if not (REPO / ".git").exists():
        raise RuntimeError("--publish requires a real git checkout")
    branch = git("branch", "--show-current")
    if not branch:
        raise RuntimeError("--publish requires an attached branch")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise RuntimeError("--publish requires a clean tracked worktree")
    git("add", "--", rel)
    git("commit", "-m", f"results(rq0): publish {path.name} summary and report")
    try:
        git("push", "origin", f"HEAD:refs/heads/{branch}")
    except subprocess.CalledProcessError as exc:
        raise RuntimeError("Committed locally but push failed; authenticate and push manually.\n" + exc.stderr) from exc
    print(f"Published to origin branch {branch}: {rel}")

if __name__ == "__main__":
    try:
        run(get_args())
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise
