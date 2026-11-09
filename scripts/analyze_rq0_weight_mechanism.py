#!/usr/bin/env python3
"""Analyze all published RQ0-v2 weights and automatically push a 100% report.

Reads the 88 immutable raw group archives; never resimulates circuits.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from dstableshots.git_publish import publish_results
from dstableshots.raw_archive import sha256_file, verify_archive
from dstableshots.rq0_weight_mechanism import (
    EXPECTED_SCENARIOS, EXPECTED_ROWS, MechanismSummary, read_scenarios,
    render_report,
)

ROOT=Path(__file__).resolve().parents[1]
SOURCE_COMMIT="90920baa018f408725bc58b1570199b163b90a06"
GROUPS=88
TOTAL_SCENARIOS=GROUPS*EXPECTED_SCENARIOS
TOTAL_OBSERVATIONS=GROUPS*EXPECTED_ROWS
VALID_ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,70}$")


def git(*args):
    return subprocess.run(["git",*args],cwd=ROOT,text=True,capture_output=True)


def check_clean_main():
    branch=git("symbolic-ref","--short","HEAD")
    if branch.returncode or branch.stdout.strip()!="main":
        raise RuntimeError("Automatic publication requires checked-out main")
    status=git("status","--porcelain","--untracked-files=no")
    if status.returncode or status.stdout.strip():
        raise RuntimeError("Tracked changes found: refusing automatic publication")
    local=git("rev-parse","HEAD")
    remote=git("ls-remote","origin","refs/heads/main")
    if (local.returncode or remote.returncode or
            not remote.stdout.strip().startswith(local.stdout.strip())):
        raise RuntimeError("Synchronize local main with origin/main before publishing")


def locate_source(run_id,group,restore_missing):
    shard=f"{run_id}-r0-g{group:03d}"
    root=ROOT/"outputs"/"rq0"/shard
    archive=ROOT/"results"/"raw_archive"/"rq0e"/shard
    index_path=archive/"archive_index.json"
    if not index_path.is_file():
        raise FileNotFoundError(f"Missing audited RQ0 v2 archive: {index_path}")
    index=json.loads(index_path.read_text())
    if index.get("run_id")!=shard or index.get("rq")!="rq0e":
        raise ValueError(f"Archive identity mismatch for group {group}")
    original=index["source_manifest"]
    if (original.get("status")!="complete" or
            original.get("study")!="v2" or
            original.get("group_index")!=group or
            original.get("observations")!=EXPECTED_ROWS or
            original.get("scenarios")!=EXPECTED_SCENARIOS or
            original.get("dataset_archive_commit")!=SOURCE_COMMIT):
        raise ValueError(f"Original source manifest invalid for {shard}")
    raw=root/"observations.csv.gz"
    if not raw.is_file():
        if not restore_missing:
            raise FileNotFoundError(
                f"{raw} missing; use --restore-missing to restore verified archive")
        root.mkdir(parents=True,exist_ok=True)
        verify_archive(archive,destination=root)
    records=[r for r in index["original_files"]
             if r["path"]=="observations.csv.gz"]
    if len(records)!=1:
        raise ValueError(f"Archive lacks unique observations.csv.gz: {shard}")
    if (raw.stat().st_size!=records[0]["bytes"] or
            sha256_file(raw)!=records[0]["sha256"]):
        raise ValueError(f"Raw data hash mismatch for {shard}: no simulation rerun")
    return raw,records[0]["sha256"]


def run(args):
    if not VALID_ID.fullmatch(args.run_id):
        raise ValueError("Invalid source run ID")
    if not 1<=args.max_groups<=88:
        raise ValueError("Group count must be 1..88")
    if args.publish and args.max_groups!=88:
        raise ValueError("Cannot publish a partial mechanism analysis")
    output=ROOT/"results"/"rq0"/args.run_id/"consensus_mechanism"
    if output.exists() and args.publish:
        raise FileExistsError("Result already exists. Do not overwrite a scientific result.")
    if args.publish:
        check_clean_main()
    summary=MechanismSummary()
    hashes={}
    for group in range(args.max_groups):
        raw,sha=locate_source(args.run_id,group,args.restore_missing)
        hashes[f"group-{group:03d}"]=sha
        shard_count=0
        for scenario in read_scenarios(raw,expected_full=True):
            summary.consume(scenario)
            shard_count+=1
        if shard_count!=EXPECTED_SCENARIOS:
            raise ValueError(f"Shard {group} scenario count mismatch")
        print(f"[{100*(group+1)/args.max_groups:06.2f}% Mechanism] "
              f"audited group {group+1}/{args.max_groups}; "
              f"paired scenarios {summary.n:,}",flush=True)
    if args.publish and summary.n!=TOTAL_SCENARIOS:
        raise ValueError("Refusing incomplete full-population publication")
    workroot=ROOT/"outputs"
    workroot.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rq0-weight-analysis-",dir=workroot) as temp:
        target=Path(temp)
        summary.tables(target)
        if args.max_groups==88:
            render_report(target,summary)
        else:
            (target/"REPORT.md").write_text(
                "# PARTIAL diagnostic smoke run; not a scientific result\n")
        manifest={
            "status":"complete" if args.max_groups==88 else "partial",
            "source_run":args.run_id,
            "source_dataset_commit":SOURCE_COMMIT,
            "source_88_shards":args.max_groups,
            "expected_complete_groups":88,
            "matched_scenarios":summary.n,
            "expected_full_scenarios":TOTAL_SCENARIOS,
            "source_policy_observations":args.max_groups*EXPECTED_ROWS,
            "full_policy_observations":TOTAL_OBSERVATIONS,
            "recorded_raw_observation_sha256_by_group":hashes,
            "offline_reference":"100k single-backend TVD to saved exact ideal, same circuit and seed",
            "ideal_used_to_set_weights":False,
            "new_experiments_or_shots":False,
            "analysis_type":"post_hoc_mechanism_diagnostic",
            "source_histogram_uncertainty_unchanged":True,
            "notes":"Overlapping subsets and replays correlated, no universal device ranking",
        }
        (target/"analysis_manifest.json").write_text(
            json.dumps(manifest,indent=2)+"\n")
        if not args.publish:
            print(f"Verified groups: {args.max_groups}; "
                  f"scenarios: {summary.n:,}. Report not pushed.",flush=True)
            return manifest
        shutil.copytree(target,output)
    message=(
        f"[100.00% RQ0v2 Mechanism] publish full 247-subset consensus "
        f"weight diagnostic ({summary.n:,} scenarios)"
    )
    commit=publish_results(ROOT,output,commit_message=message)
    print("PUBLISHED "+commit+" "+str(output/"REPORT.md"),flush=True)
    return manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run-id",default="dss-full-20261106")
    p.add_argument("--max-groups",type=int,default=88,
                   help="Fixture/smoke only if <88, never publish partial data")
    p.add_argument("--restore-missing",action="store_true",
                   help="Restore missing local ignored outputs from audited Git archives")
    p.add_argument("--publish",action="store_true",
                   help="Push final 100%-complete report using percentage-first commit")
    args=p.parse_args()
    run(args)


if __name__=="__main__":
    main()
