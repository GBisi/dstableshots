"""Serial/parallel reproducibility and resource-accounting smoke test."""
from __future__ import annotations
import csv
import gzip
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

REPO = Path(__file__).resolve().parents[1]


def _run_fixture(run_id: str, fixture: Path, workers: int):
    subprocess.run(
        [
            sys.executable, str(REPO / "scripts" / "run_rq0.py"),
            "--fixture", str(fixture), "--run-id", run_id,
            "--budgets", "20,40", "--repeats", "2", "--max-subset", "3",
            "--workers", str(workers), "--monitor-interval", "0.05",
        ],
        cwd=REPO, check=True, capture_output=True, text=True, timeout=180,
    )


def test_parallel_same_scientific_outputs_as_serial(tmp_path):
    baseline = json.loads((REPO / "tests" / "fixture_rq0.json").read_text())
    extra = json.loads(json.dumps(baseline["groups"][0]))
    extra["algorithm"] = "demo_second"
    baseline["groups"].append(extra)
    fixture = tmp_path / "fixture_two_groups.json"
    fixture.write_text(json.dumps(baseline))
    run_ids = ("rq0test_" + uuid4().hex[:10], "rq0test_" + uuid4().hex[:10])
    try:
        _run_fixture(run_ids[0], fixture, 1)
        _run_fixture(run_ids[1], fixture, 2)
        result_contents = []
        for run_id, workers in zip(run_ids, (1, 2)):
            raw = REPO / "outputs" / "rq0" / run_id / "observations.csv.gz"
            result = REPO / "results" / "rq0" / run_id
            with gzip.open(raw, "rt", newline="") as stream:
                result_contents.append(list(csv.DictReader(stream)))
            metrics = json.loads((result / "resource_summary.json").read_text())
            assert metrics["workers_requested"] == workers
            assert metrics["worker_reports_received"] == 2
            assert metrics["sample_count"] >= 1
            assert math.isfinite(metrics["job_rss_mib_peak_sampled"])
            assert metrics["job_rss_mib_peak_sampled"] > 0
            assert (result / "resource_timeseries.csv").exists()
            assert "resource utilization" in (result / "REPORT.md").read_text()
        assert result_contents[0] == result_contents[1]
    finally:
        for run_id in run_ids:
            shutil.rmtree(REPO / "outputs" / "rq0" / run_id, ignore_errors=True)
            shutil.rmtree(REPO / "results" / "rq0" / run_id, ignore_errors=True)
