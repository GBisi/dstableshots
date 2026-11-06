#!/usr/bin/env python3
"""Analyze archived-output RQ2 scientific measurements, without resimulation.

Example: python -u scripts/analyze_rq2.py
Reports are created locally and are not auto-pushed to GitHub.
"""
import argparse
import json
from pathlib import Path

from dstableshots.rq2_report import analyze

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-root", type=Path, default=ROOT / "outputs/rq2")
    p.add_argument("--output", type=Path,
                   default=ROOT / "results/rq2/rq2-exhaustive-v1")
    p.add_argument("--campaign-id", default="rq2-exhaustive-v1")
    p.add_argument("--group-start", type=int, default=0)
    p.add_argument("--group-stop", type=int, default=88)
    p.add_argument("--subset-stop", type=int, default=255,
                   help="For partial tests: 16, 32, ... or 255")
    p.add_argument("--allow-partial", action="store_true",
                   help="For tests only; do not publish partial study as complete")
    p.add_argument("--bootstrap", type=int, default=1200)
    p.add_argument("--bootstrap-seed", type=int, default=20261105)
    args = p.parse_args()
    result = analyze(args.source_root, args.output, campaign=args.campaign_id,
                     start_group=args.group_start, stop_group=args.group_stop,
                     subset_stop=args.subset_stop,
                     allow_partial=args.allow_partial, nboot=args.bootstrap,
                     bootstrap_seed=args.bootstrap_seed)
    print(json.dumps({"status": result["status"],
                      "observations": result["observations"],
                      "paired_units": result["paired_units"],
                      "groups": result["groups"],
                      "corrected_workload_labels": result["corrected_workload_labels"],
                      "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
