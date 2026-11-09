#!/usr/bin/env python3
"""Resume/audit/scientifically summarize all RQ2 B matched-shot comparisons.

Requires previously completed original RQ2 shards, not new QPU simulation.
Scientific output is deterministic across worker counts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing
import os
import shutil
import sys
import time
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from pathlib import Path

from dstableshots.git_publish import publish_results
from dstableshots.rq0_data import qsimbench_groups
from dstableshots.rq0_resources import ResourceMonitor
from dstableshots.rq2_matched_full_report import summarize
from dstableshots.rq2_matched_full_score import score_group, verified_group, TOTAL_GROUPS

ROOT=Path(__file__).resolve().parents[1]

FINGERPRINT_PATHS=(
    "scripts/run_rq2_matched_campaign.py",
    "src/dstableshots/rq2_matched_full_score.py",
    "src/dstableshots/rq2_matched_full_report.py",
    "src/dstableshots/rq2_matched_cost.py",
    "src/dstableshots/rq2_report.py",
    "src/dstableshots/rq2_core.py",
)

def scientific_fingerprint():
    digest=hashlib.sha256()
    for filename in FINGERPRINT_PATHS:
        path=ROOT/filename
        digest.update(filename.encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def arguments():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",type=Path,required=True)
    p.add_argument("--source-root",type=Path,default=ROOT/"outputs"/"rq2")
    p.add_argument("--campaign",default="rq2-exhaustive-v1")
    p.add_argument("--run-id",required=True)
    p.add_argument("--group-start",type=int,default=0)
    p.add_argument("--group-stop",type=int,default=88)
    p.add_argument("--budget",type=int,default=40000)
    p.add_argument("--epsilon",type=float,default=.005)
    p.add_argument("--patience",type=int,default=3)
    p.add_argument("--workers",type=int,default=4)
    p.add_argument("--monitor-interval",type=float,default=2)
    p.add_argument("--bootstrap",type=int,default=1200)
    p.add_argument("--publish",action="store_true",
                   help="Publish only when all 88 audited workloads are complete")
    args=p.parse_args()
    if not args.run_id.replace("_","").replace("-","").isalnum():
        p.error("Run ID may contain only letters, digits, hyphens and underscores")
    if not 0<=args.group_start<args.group_stop<=TOTAL_GROUPS:
        p.error("Invalid algorithm-size group range")
    if not 1<=args.workers<=16 or args.monitor_interval<=0 or args.bootstrap<1:
        p.error("Invalid worker/monitor/bootstrap settings")
    if (args.budget not in (10000,20000,40000,60000)
        or args.epsilon not in (.005,.01) or args.patience not in (3,5)):
        p.error("Only original RQ2 v1 stopping settings are available")
    if args.publish and (args.group_start!=0 or args.group_stop!=TOTAL_GROUPS):
        p.error("Refusing to publish a partial workload analysis")
    if not args.dataset.is_dir() or not args.source_root.is_dir():
        p.error("Missing original dataset or completed RQ2 source output directory")
    if shutil.disk_usage(ROOT).free<25*1024**3:
        p.error("Need at least 25 GiB free on the project filesystem")
    return args


def run(args):
    output=ROOT/"outputs"/"rq2_matched_cost_full"/args.run_id
    groups=output/"groups"
    report=ROOT/"results"/"rq2_matched_cost"/args.run_id
    output.mkdir(parents=True,exist_ok=True)
    config=dict(budget=args.budget,epsilon=args.epsilon,patience=args.patience)
    run_manifest=output/"run.json"
    provenance=dict(dataset=str(args.dataset.resolve()),
                    source_root=str(args.source_root.resolve()),
                    original_campaign=args.campaign,
                    group_start=args.group_start,group_stop=args.group_stop,
                    configuration=config,
                    scientific_code_sha256=scientific_fingerprint())
    if run_manifest.exists():
        if json.loads(run_manifest.read_text())!=provenance:
            raise ValueError("Run ID exists with incompatible source or settings")
    else:
        run_manifest.write_text(json.dumps(provenance,indent=2)+"\n")
    lock=output/".active.lock"
    try:
        fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError:
        raise RuntimeError(
            "This run ID has an active or stale lock. Check running processes "
            "before removing the lock; never launch duplicate analyses.")
    os.write(fd,f"pid={os.getpid()}\n".encode());os.close(fd)
    monitor=ResourceMonitor(args.monitor_interval).start()
    started=time.process_time()
    completed=0
    reused=0
    try:
        iterator=enumerate(qsimbench_groups(args.dataset,args.group_stop))
        if args.workers==1:
            for i,group in iterator:
                if i<args.group_start:continue
                result=score_group(i,group,args.dataset,args.source_root,groups,
                                   args.campaign,config)
                completed+=1;reused+=int(result.get("skipped",False))
                print(f"Scored {completed}/{args.group_stop-args.group_start}: "
                      f"{result['algorithm']}/{result['qubits']} "
                      f"{result['rows']:,} rows; resumed={bool(result.get('skipped'))}",
                      flush=True)
        else:
            # Spawn rather than fork while the parent owns a DuckDB Parquet reader.
            context=multiprocessing.get_context("spawn")
            with ProcessPoolExecutor(max_workers=args.workers,mp_context=context) as pool:
                pending={}
                def drain():
                    nonlocal completed,reused
                    done,_=wait(tuple(pending),return_when=FIRST_COMPLETED)
                    for future in done:
                        index=pending.pop(future)
                        result=future.result()
                        completed+=1;reused+=int(result.get("skipped",False))
                        print(f"Scored {completed}/{args.group_stop-args.group_start}: "
                              f"group {index:03d} "
                              f"{result['algorithm']}/{result['qubits']} "
                              f"{result['rows']:,} rows; "
                              f"resumed={bool(result.get('skipped'))}",flush=True)
                for i,group in iterator:
                    if i<args.group_start:continue
                    if verified_group(groups,i,config) is not None:
                        completed+=1;reused+=1
                        print(f"Resumed group {i:03d} "
                              f"({completed}/{args.group_stop-args.group_start})",
                              flush=True)
                        continue
                    while len(pending)>=args.workers*2:
                        drain()
                    future=pool.submit(score_group,i,group,args.dataset,
                                       args.source_root,groups,args.campaign,config)
                    pending[future]=i
                while pending:
                    drain()
        if completed!=args.group_stop-args.group_start:
            raise ValueError("Incomplete group enumeration")
        if report.exists():
            saved=json.loads((report/"analysis_manifest.json").read_text())
            if (saved["configuration"]!=config or
                saved["workload_clusters"]!=completed or
                saved["status"]!=("complete" if completed==88 else "partial")):
                raise ValueError("Conflicting pre-existing compact analysis")
            print("Reusing existing compact report:",report,flush=True)
        else:
            pending_report=output/"compact-report.pending"
            if pending_report.exists():
                # Own nonpublished partial report only, never original source or scored data.
                shutil.rmtree(pending_report)
            summarize(groups,pending_report,start=args.group_start,
                      stop=args.group_stop,config=config,draws=args.bootstrap)
            report.parent.mkdir(parents=True,exist_ok=True)
            pending_report.replace(report)
        manifest_path=report/"analysis_manifest.json"
        result_manifest=json.loads(manifest_path.read_text())
        if (result_manifest.get("scientific_code_sha256") not in
            (None,provenance["scientific_code_sha256"])):
            raise ValueError("Completed report uses a different scientific code revision")
        result_manifest.update(
            run_id=args.run_id,
            original_dataset=provenance["dataset"],
            original_source_root=provenance["source_root"],
            original_campaign=args.campaign,
            scientific_code_sha256=provenance["scientific_code_sha256"])
        manifest_path.write_text(json.dumps(result_manifest,indent=2)+"\n")
        if args.publish:
            meta=json.loads((report/"analysis_manifest.json").read_text())
            if meta["status"]!="complete" or meta["workload_clusters"]!=88:
                raise ValueError("Full RQ2 B analysis required for publication")
            commit=publish_results(
                ROOT,report,
                commit_message=f"analysis(rq2): full matched-stop cost {args.run_id}")
            print("Published compact full-universe report:",commit,flush=True)
        print(f"Complete: {completed} workload groups "
              f"({reused} reused); compact report {report}",flush=True)
    finally:
        monitor.finish(output,
                       parent_cpu_seconds=time.process_time()-started,
                       parallel_workers=args.workers)
        lock.unlink(missing_ok=True)


if __name__=="__main__":
    run(arguments())
