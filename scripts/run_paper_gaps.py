#!/usr/bin/env python3
"""Three focused, read-only paper-gap analyses of the existing DSS archive.

G1 single-versus-distributed paired fixed-shot comparison (test groups only).
G3 finite-source multinomial bootstrap (algorithm sizes 4/14).
G4 original versus 200-total-shot global convergence detector clock.

Group outputs are atomic, hash-verified and resumable; results are compact
and published only for the complete fixed protocol via guarded git_publish.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import multiprocessing
import os
import shutil
import time
from concurrent.futures import FIRST_COMPLETED,ProcessPoolExecutor,wait
from pathlib import Path

from dstableshots.git_publish import publish_results
from dstableshots.paper_gap_report import summarize
from dstableshots.paper_gap_scoring import (
    corrected_split,score_g1,score_g3,score_g4,training_ranks,
)
from dstableshots.rq0_data import qsimbench_groups
from dstableshots.rq0_resources import ResourceMonitor

ROOT=Path(__file__).resolve().parents[1]
CODE_FILES=(
    "protocols/PAPER_GAPS_1_3_4_v1.md",
    "scripts/run_paper_gaps.py",
    "src/dstableshots/paper_gap_core.py",
    "src/dstableshots/paper_gap_scoring.py",
    "src/dstableshots/paper_gap_report.py",
    "src/dstableshots/rq0_core.py",
    "src/dstableshots/rq1_core.py",
    "src/dstableshots/rq0_data.py",
)
SOURCE="90920baa018f408725bc58b1570199b163b90a06"


def fingerprint():
    h=hashlib.sha256()
    for rel in CODE_FILES:
        h.update(rel.encode())
        h.update(hashlib.sha256((ROOT/rel).read_bytes()).digest())
    return h.hexdigest()


def checksum(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):
            h.update(block)
    return h.hexdigest()


def parameters():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--dataset",type=Path,required=True)
    ap.add_argument("--mode",required=True,choices=("g1","g3","g4"))
    ap.add_argument("--run-id",required=True)
    ap.add_argument("--group-start",type=int,default=0)
    ap.add_argument("--group-stop",type=int,default=88)
    ap.add_argument("--budget",type=int,default=40000)
    ap.add_argument("--repeats",type=int,default=3)
    ap.add_argument("--epsilon",type=float,default=.005)
    ap.add_argument("--outer",type=int,default=32)
    ap.add_argument("--inner",type=int,default=3)
    ap.add_argument("--workers",type=int,default=4)
    ap.add_argument("--monitor-interval",type=float,default=2)
    ap.add_argument("--bootstrap",type=int,default=1200)
    ap.add_argument("--publish",action="store_true")
    a=ap.parse_args()
    if not a.dataset.is_dir():
        ap.error("Restored QSimBench++ archive not found")
    if not a.run_id.replace("-","").replace("_","").isalnum():
        ap.error("Run ID may contain only letters, digits, dash and underscore")
    if (not 0<=a.group_start<a.group_stop<=88 or not 1<=a.workers<=16
        or a.monitor_interval<=0 or a.bootstrap<1
        or a.repeats<1 or a.outer<1 or a.inner<1
        or a.budget<1600 or a.budget%400):
        ap.error("Invalid range, budget, repetitions or resources")
    if a.publish and (a.group_start!=0 or a.group_stop!=88 or
                      a.budget!=40000 or a.repeats!=3 or
                      a.epsilon!=.005 or a.outer!=32 or a.inner!=3):
        ap.error("Publishing requires complete frozen primary design")
    if a.mode=="g4" and a.budget%800:
        ap.error("G4 requires every QPU to have 50-shot batch aligned caps")
    if shutil.disk_usage(ROOT).free<25*1024**3:
        ap.error("Need 25 GiB free on project /raid filesystem")
    return a


def planned(mode,alg,size):
    if mode=="g1":
        return corrected_split(alg,size)=="test"
    if mode=="g3":
        return size in (4,14)
    return True


def rows_per_group(mode,a):
    if mode=="g1":
        return 5*a.repeats*71*2
    if mode=="g3":
        return 5*a.outer*a.inner*2
    return 5*a.repeats*9*2


def score_one(index,group,a,prior,output,code_sha,params):
    output=Path(output)
    path=output/f"g{index:03d}.csv.gz"
    meta_path=output/f"g{index:03d}.json"
    if meta_path.exists():
        meta=json.loads(meta_path.read_text())
        if (meta.get("status")!="complete" or
            meta.get("scientific_code_sha256")!=code_sha or
            meta.get("configuration")!=params or
            meta.get("group_index")!=index or
            meta.get("rows")!=rows_per_group(a.mode,a) or
            not path.is_file() or meta.get("sha256")!=checksum(path)):
            raise ValueError(f"Incompatible or corrupted saved group {index}")
        return dict(meta,skipped=True)
    if path.exists():
        raise ValueError(f"Orphan scored group {index}; inspect rather than overwrite")
    tmp=output/f"g{index:03d}.csv.gz.tmp"
    tmp.unlink(missing_ok=True)
    if a.mode=="g1":
        n=score_g1(index,group,a.dataset,prior,tmp,budget=a.budget,
                   repeats=a.repeats)
    elif a.mode=="g3":
        n=score_g3(index,group,a.dataset,tmp,budget=a.budget,
                   outer=a.outer,inner=a.inner)
    else:
        n=score_g4(index,group,a.dataset,tmp,budget=a.budget,
                   repeats=a.repeats,epsilon=a.epsilon)
    if n!=rows_per_group(a.mode,a):
        raise ValueError(f"Group {index}: incomplete {a.mode} rows {n}")
    os.replace(tmp,path)
    record=dict(status="complete",group_index=index,
                algorithm=group["algorithm"],qubits=int(group["size"]),
                mode=a.mode,configuration=params,rows=n,
                source_archive_commit=SOURCE,sha256=checksum(path),
                scientific_code_sha256=code_sha)
    tmpmeta=output/f"g{index:03d}.json.tmp"
    tmpmeta.write_text(json.dumps(record,indent=2)+"\n")
    os.replace(tmpmeta,meta_path)
    return record


def check_original_rq1e_fixed(report, budget):
    """Verify same streams and fixed estimator against immutable RQ1-E F.

    Only the exact 40k primary full G1 test study can be compared this way.
    Any mismatch prevents a spurious main-paper superiority claim.
    """
    source=ROOT/"results"/"rq1_exhaustive"/"rq1e-v11-six-ceilings-16w"/"by_subset_size.csv"
    if not source.is_file():
        raise FileNotFoundError("Missing archived RQ1-E comparison table")
    with source.open(newline="") as f:
        original=list(csv.DictReader(f))
    with (report/"absolute_ideal_tvd.csv").open(newline="") as f:
        new=list(csv.DictReader(f))
    for m in (4,8):
        for merger in ("uniform","consensus_frozen"):
            candidates=[x for x in original
                if (x["split"]=="test" and int(x["subset_size"])==m
                    and int(x["budget"])==budget and
                    x["merger"]==merger and x["method"]=="F"
                    and float(x["epsilon"])==.005)]
            ours=[x for x in new
                if (x["subset_size"]==str(m) and
                    x["merger"]==merger and x["policy"]=="distributed_fixed")]
            if len(candidates)!=1 or len(ours)!=1:
                raise ValueError("Missing frozen RQ1-E F verification cell")
            prior=float(candidates[0]["mean_ideal_tvd"])
            measured=float(ours[0]["mean_ideal_tvd"])
            if abs(prior-measured)>1e-8:
                raise ValueError(
                    f"RQ1-E fixed replay mismatch M={m} merger={merger}: "
                    f"original {prior}, reconstruction {measured}")
    return True


def execute(a):
    output=ROOT/"outputs"/"paper_validation"/a.run_id
    groups=output/"groups"
    final=ROOT/"results"/"paper_validation"/a.run_id
    params=dict(mode=a.mode,budget=a.budget,repeats=a.repeats,
                epsilon=a.epsilon,outer=a.outer,inner=a.inner)
    code_sha=fingerprint()
    output.mkdir(parents=True,exist_ok=True)
    groups.mkdir(parents=True,exist_ok=True)
    ledger=dict(dataset=str(a.dataset.resolve()),mode=a.mode,
                group_start=a.group_start,group_stop=a.group_stop,
                configuration=params,source_archive_commit=SOURCE,
                scientific_code_sha256=code_sha)
    lock=output/".active.lock"
    try:
        fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
    except FileExistsError:
        raise RuntimeError("Run may be active; check running process before removing stale lock")
    os.write(fd,f"pid={os.getpid()}\n".encode())
    os.close(fd)
    monitor=None
    t0=time.process_time()
    try:
        prior=None
        if a.mode=="g1":
            prior=training_ranks(a.dataset,qsimbench_groups(a.dataset,88))
            ledger["validation_training_workloads"]=prior["training_workloads"]
            ledger["validation_global_scores"]=prior["global_scores"]
            ledger["validation_family_scores"]=prior["family_scores"]
        plan_path=output/"run_manifest.json"
        if plan_path.exists():
            if json.loads(plan_path.read_text())!=ledger:
                raise ValueError("Run ID is bound to incompatible code/configuration")
        else:
            plan_path.write_text(json.dumps(ledger,indent=2)+"\n")
        monitor=ResourceMonitor(a.monitor_interval).start()
        expected=[]
        completed=[]
        iterator=enumerate(qsimbench_groups(a.dataset,a.group_stop))
        if a.workers==1:
            for index,group in iterator:
                if not a.group_start<=index<a.group_stop:
                    continue
                if not planned(a.mode,group["algorithm"],int(group["size"])):
                    continue
                expected.append(index)
                result=score_one(index,group,a,prior,groups,code_sha,params)
                completed.append(index)
                print(f"{a.mode} {len(completed)} workloads: "
                      f"group {index:03d} {result['rows']} rows "
                      f"(resumed={bool(result.get('skipped'))})",flush=True)
        else:
            ctx=multiprocessing.get_context("spawn")
            with ProcessPoolExecutor(max_workers=a.workers,mp_context=ctx) as pool:
                futures={}
                def drain():
                    ready,_=wait(tuple(futures),return_when=FIRST_COMPLETED)
                    for future in ready:
                        index=futures.pop(future)
                        result=future.result()
                        completed.append(index)
                        print(f"{a.mode} {len(completed)}/{len(expected)} "
                              f"group {index:03d} {result['rows']} rows "
                              f"(resumed={bool(result.get('skipped'))})",
                              flush=True)
                for index,group in iterator:
                    if not a.group_start<=index<a.group_stop:
                        continue
                    if not planned(a.mode,group["algorithm"],int(group["size"])):
                        continue
                    expected.append(index)
                    while len(futures)>=2*a.workers:
                        drain()
                    futures[pool.submit(score_one,index,group,a,prior,
                                        groups,code_sha,params)]=index
                while futures:
                    drain()
        if sorted(completed)!=expected or not expected:
            raise ValueError("Incomplete planned paper-gap groups")
        if a.publish and a.mode=="g1" and len(expected)!=67:
            raise ValueError("Unexpected corrected test workload count")
        if a.publish and a.mode=="g3" and len(expected)!=16:
            raise ValueError("Unexpected G3 family × qubit-size workload count")
        if a.publish and a.mode=="g4" and len(expected)!=88:
            raise ValueError("Unexpected full clock sensitivity workload count")
        file_pairs=[(gi,groups/f"g{gi:03d}.csv.gz") for gi in expected]
        total=sum(json.loads((groups/f"g{gi:03d}.json").read_text())["rows"]
                  for gi in expected)
        if total!=len(expected)*rows_per_group(a.mode,a):
            raise ValueError("Incomplete paired result coverage")
        if not final.exists():
            staging=output/"report.partial"
            if staging.exists():
                shutil.rmtree(staging)
            meta=summarize(a.mode,file_pairs,staging,draws=a.bootstrap,
                           extra=dict(configuration=params,source_commit=SOURCE,
                                      training=prior,source_groups=expected,
                                      scientific_code_sha256=code_sha,
                                      all_expected_test=bool(a.mode!="g1" or len(expected)==67)))
            if meta["rows"]!=total:
                raise AssertionError("Reporter row total mismatch")
            final.parent.mkdir(parents=True,exist_ok=True)
            staging.replace(final)
        else:
            published=json.loads((final/"analysis_manifest.json").read_text())
            if (published.get("rows")!=total or published.get("mode")!=a.mode or
                published.get("scientific_code_sha256")!=code_sha):
                raise ValueError("Conflicting existing report")
        if a.mode=="g1" and len(expected)==67 and a.budget==40000 and a.repeats==3:
            check_original_rq1e_fixed(final,a.budget)
            print("Original RQ1-E F reconstruction checks: passed for M=4/8, both mergers",flush=True)
        if a.publish:
            sha=publish_results(ROOT,final,
                commit_message=f"analysis(paper): {a.mode} completed {a.run_id}")
            print("Safely published:",sha,flush=True)
        print(f"Completed {a.mode}: {len(expected)} groups, {total:,} paired rows. "
              f"Compact report: {final}",flush=True)
    finally:
        if monitor is not None:
            monitor.finish(output,parent_cpu_seconds=time.process_time()-t0,
                           parallel_workers=a.workers)
        lock.unlink(missing_ok=True)


if __name__=="__main__":
    execute(parameters())
