#!/usr/bin/env python3
"""Recover completed RQ1-E raw observations after a report-stage failure.

Does NOT re-run any shots, modify the raw observations, or claim missing CPU data.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

from dstableshots.rq1_exhaustive_report import analyze_exhaustive

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-id", required=True)
    args = p.parse_args()
    if not args.run_id.replace("-", "").replace("_", "").isalnum():
        p.error("Invalid run id")
    local = ROOT / "outputs" / "rq1_exhaustive" / args.run_id
    published = ROOT / "results" / "rq1_exhaustive" / args.run_id
    raw = local / "observations.csv.gz"
    manifest = local / "manifest.json"
    if not (raw.is_file() and manifest.is_file()):
        p.error("Raw observations and completed manifest are both required; no resimulation will occur")
    metadata = json.loads(manifest.read_text())
    if metadata.get("subset_mode") != "exhaustive" or not metadata.get("utc_finished"):
        p.error("Only completed exhaustive replay observations can be recovered")
    if (published / "manifest.json").exists() or (published / "REPORT.md").exists():
        p.error("Report already exists or is partial; refusing to overwrite it")
    published.mkdir(parents=True, exist_ok=True)
    print("Recovering report from existing immutable observations:", raw, flush=True)
    analyze_exhaustive(local, published)
    # A new runner can preserve these files on analysis failure. The older
    # runner did not, so report missing telemetry rather than inventing it.
    for name in ("resource_summary.json", "resource_timeseries.csv"):
        item = local / name
        if item.is_file():
            shutil.copy2(item, published / name)
    if not (published / "resource_summary.json").exists():
        with (published / "REPORT.md").open("a", encoding="utf-8") as stream:
            stream.write(
                "\n## Resource metrics\n\nCPU/RAM monitor data were lost "
                "when the previous report import failed. These scientific "
                "results cannot serve as a complete worker-throughput benchmark.\n"
            )
        print("WARNING: original CPU/RAM telemetry was not saved; rerun benchmark with a fresh ID.", flush=True)
    print("Recovered report:", published, flush=True)
    print("Unmodified source:", raw, flush=True)


if __name__ == "__main__":
    main()
