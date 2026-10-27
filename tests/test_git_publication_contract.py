"""Prevent future RQ2 (and other experiment runners) from duplicating fragile Git pushes.

The assertion runs for every run_rq*.py file created later.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def test_all_experiment_runners_share_git_publisher():
    runners = list((ROOT/"scripts").glob("run_rq*.py"))
    assert runners
    for runner in runners:
        source = runner.read_text(encoding="utf-8")
        if "--publish" not in source:
            continue
        assert "from dstableshots.git_publish import publish_results" in source, (
            f"{runner} must import the shared safe Git publisher"
        )
        assert 'subprocess.run(["git"' not in source, (
            f"{runner} has direct subprocess-based Git operations"
        )
