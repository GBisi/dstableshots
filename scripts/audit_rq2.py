#!/usr/bin/env python3
"""Audit already finished RQ2 shard without publishing or modifying it."""
import argparse
import json
from pathlib import Path
from dstableshots.rq2_audit import audit_run

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source",type=Path)
    args=parser.parse_args()
    print(json.dumps(audit_run(args.source),indent=2))
