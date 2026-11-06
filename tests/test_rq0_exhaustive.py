"""RQ0 v2 scope, deterministic exact-subset reporting and full-grid counts."""
import csv
import gzip
import json
from itertools import combinations

import numpy as np
import pytest

from dstableshots.rq0_core import subsets, estimate_all
from dstableshots.rq0_exhaustive_report import aggregate_exact_subset, analyze_exhaustive


def test_eight_backends_have_247_distributed_subsets():
    devices = tuple(f"Q{j}" for j in range(8))
    combos = list(subsets(devices, 2, 8))
    assert len(combos) == sum(len(list(combinations(devices, k)))
                              for k in range(2, 9)) == 247
    assert len(set(combos)) == 247


def test_two_qpu_consensus_equals_uniform():
    counts = np.asarray([[7, 3, 0], [2, 4, 4]], dtype=int)
    result = estimate_all(counts)
    np.testing.assert_allclose(result["uniform"][0], result["consensus"][0])
    np.testing.assert_allclose(result["uniform"][0],
                               result["robust_consensus"][0])


def test_streamed_exhaustive_tables(tmp_path):
    rawdir = tmp_path / "raw"
    rawdir.mkdir()
    raw = rawdir / "observations.csv.gz"
    columns = ["split", "algorithm", "qubits", "subset_size", "subset",
               "allocation", "budget", "policy", "ideal_tvd"]
    with gzip.open(raw, "wt", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, columns)
        writer.writeheader()
        for value in (0.04, 0.08):
            writer.writerow(dict(split="test", algorithm="bv", qubits="4",
                                 subset_size="2", subset="Q0+Q1",
                                 allocation="equal", budget="10000",
                                 policy="uniform", ideal_tvd=value))
    (rawdir / "manifest.json").write_text(
        json.dumps({"study": "v2", "partial": True,
                    "dataset_archive_commit": "fixture"}))
    stats, coverage = aggregate_exact_subset(raw)
    assert coverage == {"observations": 2, "distributed_subsets": 1, "groups": 1}
    assert len(stats["by_exact_subset"]) == 1
    out = tmp_path / "results"
    (out).mkdir()
    (out / "REPORT.md").write_text("# Test\n")
    analyze_exhaustive(raw, out)
    with (out / "by_exact_subset.csv").open(newline="") as f:
        row = next(csv.DictReader(f))
    assert int(row["n"]) == 2
    assert float(row["mean_ideal_tvd"]) == pytest.approx(0.06)
    assert float(row["fraction_tvd_le_0p05"]) == pytest.approx(0.5)
    assert (out / "by_exact_subset_algorithm.csv").exists()
    assert (out / "by_exact_subset_qubits.csv").exists()
    assert (out / "by_exact_subset_workload.csv.gz").exists()


def test_complete_manifest_requires_full_247_universe(tmp_path):
    rawdir = tmp_path / "raw"
    rawdir.mkdir()
    with gzip.open(rawdir / "observations.csv.gz", "wt") as f:
        f.write("algorithm,qubits,subset_size,subset,split,allocation,budget,policy,ideal_tvd\n")
        f.write("ae,4,2,Q0+Q1,test,equal,10000,uniform,0.4\n")
    (rawdir / "manifest.json").write_text(
        json.dumps({"study": "v2", "partial": False}))
    out = tmp_path / "out"
    with pytest.raises(ValueError, match="Full RQ0 v2 coverage failed"):
        analyze_exhaustive(rawdir / "observations.csv.gz", out)
