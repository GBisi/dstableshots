"""Resumable RQ2 B matched-executed-shot scorer; original RQ2 is read-only.

Each workload is a separate audited scientific unit. Writes atomic local
compressed outputs, not new scheduler simulations or online oracle decisions.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import os
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from .rq0_core import stable_seed, tvd
from .rq0_data import NOISY_BACKENDS, references_and_counts
from .rq1_core import sample_stream
from .rq2_core import POLICIES
from .rq2_matched_cost import matched_delta, uniform_prefix
from .rq2_report import _check_manifest, SOURCE_COMMIT

TOTAL_GROUPS = 88
SOURCE_SPLIT_SEED = 20261026
SUBSETS = 247
SEEDS = 5
REPEATS = 3
MERGERS = ("uniform", "consensus_frozen")
ROWS_PER_GROUP = SUBSETS * SEEDS * REPEATS * len(MERGERS) * len(POLICIES)
UNIFORM_PER_GROUP = SUBSETS * SEEDS * REPEATS * len(MERGERS)

FIELDS = (
    "group_index", "algorithm", "qubits", "split_corrected", "dataset_seed",
    "subset", "subset_qpus", "budget", "repeat", "merger", "policy", "epsilon",
    "patience", "shots", "policy_ideal_tvd", "uniform_same_shots_ideal_tvd",
    "signed_allocation_delta_tvd", "within_relative_1pct",
    "within_relative_5pct", "stopped_early",
)


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def verified_group(groups_dir, index, configuration):
    base = groups_dir / f"g{index:03d}"
    manifest_file = base.with_suffix(".json")
    data_file = groups_dir / f"g{index:03d}.csv.gz"
    if not manifest_file.exists():
        return None
    meta = json.loads(manifest_file.read_text())
    if (meta.get("status") != "complete" or
        meta.get("configuration") != configuration or
        meta.get("group_index") != index or
        meta.get("rows") != ROWS_PER_GROUP or
        meta.get("uniform_checks") != UNIFORM_PER_GROUP or
        not data_file.is_file() or meta.get("sha256") != sha256_file(data_file)):
        raise ValueError(f"Corrupt or incompatible completed group {index}")
    return meta


def score_group(index, group, dataset, source_root, groups_dir, campaign, config):
    """Score one original algorithm/qubit-size workload, all 16 RQ2 shards."""
    dataset, source_root, groups_dir = map(Path, (dataset, source_root, groups_dir))
    groups_dir.mkdir(parents=True, exist_ok=True)
    old = verified_group(groups_dir, index, config)
    if old:
        return dict(old, skipped=True)
    alg, qubits = group["algorithm"], int(group["size"])
    if not 0 <= index < TOTAL_GROUPS:
        raise ValueError("Invalid group index")
    source_counts, ideals, _ = references_and_counts(dataset, group, verify_circuits=True)
    names = tuple(sorted(NOISY_BACKENDS))
    if set(source_counts) != set(range(SEEDS)) or any(
        set(x) != set(names) for x in source_counts.values()
    ):
        raise ValueError("Original archived source must have five seeds and eight QPUs")
    choices = [t for m in range(1, 9) for t in combinations(names, m)]
    split = ("validation" if stable_seed(SOURCE_SPLIT_SEED, alg, qubits) % 5 == 0
             else "test")
    budget, eps, patience = config["budget"], config["epsilon"], config["patience"]
    streams = {}
    observed = set()
    counts = defaultdict(int)
    n = 0
    n_uniform = 0
    final = groups_dir / f"g{index:03d}.csv.gz"
    tmp = groups_dir / f"g{index:03d}.csv.gz.tmp"
    tmp.unlink(missing_ok=True)
    with gzip.open(tmp, "wt", newline="", encoding="utf-8", compresslevel=4) as dest:
        writer = csv.DictWriter(dest, fieldnames=FIELDS)
        writer.writeheader()
        for start in range(0, 255, 16):
            end = min(start + 16, 255)
            folder = source_root / (
                f"{campaign}-g{index:03d}-s{start:03d}-{end:03d}"
            )
            meta = json.loads((folder / "manifest.json").read_text())
            audit = json.loads((folder / "audit.json").read_text())
            _check_manifest(meta, campaign, index, start, end)
            if (audit.get("status") != "verified" or
                audit.get("observations") != meta["observations"] or
                (meta["algorithm"], int(meta["qubits"])) != (alg, qubits)):
                raise ValueError(f"Source audit or workload mismatch: {folder}")
            shard_rows = 0
            previous = None
            cache = {}
            with gzip.open(folder / "observations.csv.gz", "rt",
                           newline="", encoding="utf-8") as source:
                for row in csv.DictReader(source):
                    if (row["arm"] != "B_global" or
                        int(row["budget"]) != budget or
                        float(row["epsilon"]) != eps or
                        int(row["patience"]) != patience or
                        int(row["subset_qpus"]) < 2):
                        continue
                    seed = int(row["dataset_seed"])
                    repeat = int(row["repeat"])
                    subset = tuple(row["subset"].split("+"))
                    merger = row["merger"]
                    policy = row["policy"]
                    shots = int(row["shots"])
                    if not (seed in range(SEEDS) and repeat in range(REPEATS)
                            and merger in MERGERS and policy in POLICIES
                            and subset in choices[start:end] and len(subset) >= 2
                            and 200 * len(subset) <= shots <= budget
                            and shots % 50 == 0):
                        raise ValueError("Unexpected original RQ2 factorial cell")
                    trial = (seed, repeat, subset, merger)
                    if trial != previous:
                        cache = {}
                        previous = trial
                    stream_key = (seed, repeat)
                    if stream_key not in streams:
                        streams[stream_key] = {
                            backend: sample_stream(
                                source_counts[seed][backend], budget,
                                stable_seed(meta["seed"], alg, qubits, seed,
                                            backend, budget, repeat, "rq2"))
                            for backend in names
                        }
                    if shots not in cache:
                        prefix = [streams[stream_key][q] for q in subset]
                        cache[shots] = uniform_prefix(
                            prefix, shots, merger, outcomes=len(ideals[seed]))
                    ref = cache[shots]
                    frozen_weights = np.asarray(
                        json.loads(row["merge_weights"]), dtype=float)
                    if not np.allclose(frozen_weights, ref["weights"],
                                       rtol=0, atol=1e-12):
                        raise ValueError("Original and reconstructed weights disagree")
                    uniform_error = tvd(ref["estimate"], ideals[seed])
                    policy_error = float(row["ideal_tvd"])
                    if policy == "static_uniform":
                        n_uniform += 1
                        if abs(policy_error - uniform_error) > 5e-10:
                            raise ValueError("Original static uniform self-check failed")
                    cell = (seed, repeat, subset, merger, policy)
                    if cell in observed:
                        raise ValueError("Duplicate original B outcome")
                    observed.add(cell)
                    if shots < budget and row["stop_reason"] != "global_stable":
                        raise ValueError("Invalid early-stop reason")
                    diff = matched_delta(policy_error, uniform_error)
                    writer.writerow(dict(
                        group_index=index, algorithm=alg, qubits=qubits,
                        split_corrected=split, dataset_seed=seed,
                        subset=row["subset"], subset_qpus=len(subset),
                        budget=budget, repeat=repeat, merger=merger,
                        policy=policy, epsilon=eps, patience=patience,
                        shots=shots, policy_ideal_tvd=policy_error,
                        uniform_same_shots_ideal_tvd=uniform_error,
                        signed_allocation_delta_tvd=diff["delta_tvd"],
                        within_relative_1pct=int(diff["within_relative_1pct"]),
                        within_relative_5pct=int(diff["within_relative_5pct"]),
                        stopped_early=int(shots < budget)))
                    n += 1
                    shard_rows += 1
                    counts[subset] += 1
            expected = (sum(len(s) >= 2 for s in choices[start:end]) *
                        SEEDS * REPEATS * len(MERGERS) * len(POLICIES))
            if shard_rows != expected:
                raise ValueError(f"Incomplete source shard {folder}: {shard_rows}/{expected}")
    if n != ROWS_PER_GROUP or n_uniform != UNIFORM_PER_GROUP or any(
        counts[s] != SEEDS * REPEATS * len(MERGERS) * len(POLICIES)
        for s in choices if len(s) >= 2
    ):
        raise ValueError("Missing exhaustive RQ2 B cells")
    os.replace(tmp, final)
    info = dict(status="complete", configuration=config, group_index=index,
                algorithm=alg, qubits=qubits, split_corrected=split,
                source_commit=SOURCE_COMMIT, rows=n,
                uniform_checks=n_uniform, subsets=SUBSETS, source_shards=16,
                sha256=sha256_file(final))
    tmpmeta = groups_dir / f"g{index:03d}.json.tmp"
    tmpmeta.write_text(json.dumps(info, indent=2) + "\n")
    os.replace(tmpmeta, groups_dir / f"g{index:03d}.json")
    return info
