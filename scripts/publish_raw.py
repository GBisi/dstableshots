#!/usr/bin/env python3
"""Backfill completed RQ0/RQ1/RQ1-E/RQ2 outputs to main, losslessly.

Use with existing --source outputs/<rq>/<run> folders. New source-data
RQ2 shards invoke the same module automatically at successful completion.
"""
import argparse
import json
from pathlib import Path

from dstableshots.raw_archive import archive_and_publish, verify_archive

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rq",help="e.g. rq0, rq1, rq1e, rq1followup, rq2")
    p.add_argument("--source",type=Path,help="existing complete run under outputs/")
    p.add_argument("--run-id",help="archive ID; must match manifest run_id")
    p.add_argument("--verify",type=Path,help="verify an existing archive directory")
    p.add_argument("--restore-to",type=Path,help="restore while verifying archive")
    a=p.parse_args()
    if a.verify:
        if a.rq or a.source or a.run_id:
            p.error("--verify cannot be mixed with source publication")
        index=verify_archive(a.verify,destination=a.restore_to)
        print(json.dumps(dict(status="verified",rq=index["rq"],
            run_id=index["run_id"],files=len(index["original_files"]),
            parts=len(index["parts"]),archive_sha256=index["archive_sha256"]),indent=2))
        return
    if not a.rq or not a.source or not a.run_id or a.restore_to:
        p.error("Use --rq, --source and --run-id, or --verify [--restore-to]")
    directory,sha=archive_and_publish(ROOT,a.source,a.rq,a.run_id)
    print(json.dumps(dict(status="pushed",git_sha=sha,
        archive=str(directory)),indent=2))


if __name__=="__main__":
    main()
