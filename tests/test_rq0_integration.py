"""End-to-end fixture exercise; no DuckDB/Qiskit/benchmark data required."""
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path
from uuid import uuid4

REPO = Path(__file__).resolve().parents[1]

def test_end_to_end_fixture():
    run_id = "test_" + uuid4().hex[:12]
    raw = REPO / "outputs" / "rq0" / run_id
    report = REPO / "results" / "rq0" / run_id
    try:
        p = subprocess.run([
            sys.executable, str(REPO / "scripts" / "run_rq0.py"),
            "--fixture", str(REPO / "tests" / "fixture_rq0.json"),
            "--run-id", run_id, "--budgets", "20,40", "--repeats", "1",
            "--max-subset", "3"
        ], cwd=REPO, capture_output=True, text=True)
        assert p.returncode == 0, p.stderr
        cfg = json.loads((report / "manifest.json").read_text())
        assert cfg["partial"] and cfg["observations"] > 0
        with (report / "summary.csv").open(newline="") as f:
            summaries = list(csv.DictReader(f))
        assert any(x["policy"] == "single" for x in summaries)
        assert any(x["policy"] == "consensus" for x in summaries)
        assert (report / "paired_effects.csv").is_file()
        assert (report / "REPORT.md").is_file()
        assert (report / "fidelity_vs_shots_equal.png").is_file()
        p = subprocess.run([
            sys.executable, str(REPO / "scripts" / "run_rq0.py"),
            "--fixture", str(REPO / "tests" / "fixture_rq0.json"),
            "--run-id", run_id + "no", "--publish"
        ], cwd=REPO, capture_output=True, text=True)
        assert p.returncode != 0 and "Publishing is forbidden" in p.stderr
    finally:
        shutil.rmtree(raw, ignore_errors=True)
        shutil.rmtree(report, ignore_errors=True)
