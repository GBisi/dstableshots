#!/usr/bin/env python3
"""Regenerate aggregate analyses from an existing RQ0 observation stream."""
import argparse
from pathlib import Path
from dstableshots.rq0_report import analyze

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-id", required=True)
    p.add_argument("--source", type=Path, help="Override outputs/rq0/<run-id>")
    args = p.parse_args()
    base = Path(__file__).resolve().parents[1]
    source = args.source or (base / "outputs" / "rq0" / args.run_id)
    dest = base / "results" / "rq0" / args.run_id
    analyze(source, dest)
    print(f"Regenerated analysis: {dest}")
