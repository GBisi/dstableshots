#!/usr/bin/env python3
"""Benchmark RQ1-E exhaustive (247-subset) replay throughput and CPU/RAM scaling.

Partial, scientific-hash-verified, sequential runs, never auto-published.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
ALGORITHMS=("ae","bv","dj","qaoa","qft","qnn","randomcircuit","vqe_real_amp")
SIZES=(4,9,14)


def digest(path):
    d=hashlib.sha256()
    with gzip.open(path,"rb") as stream:
        for block in iter(lambda:stream.read(1024*1024),b""):
            d.update(block)
    return d.hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",type=Path,required=True)
    p.add_argument("--workers",default="4,8,12,16")
    p.add_argument("--run-prefix",default="rq1e-parallel-profile-v1")
    p.add_argument("--budget",type=int,default=10000)
    p.add_argument("--epsilons",default="0.005")
    p.add_argument("--repeats",type=int,default=1)
    p.add_argument("--groups",default=",".join(f"{a}/{q}" for a in ALGORITHMS for q in SIZES))
    p.add_argument("--monitor-interval",type=float,default=2)
    args=p.parse_args()
    workers=[int(x) for x in args.workers.split(",")]
    if len(workers)!=len(set(workers)) or not all(1<=n<=32 for n in workers):
        p.error("Worker counts must be distinct and between 1 and 32")
    if args.budget<3600 or args.repeats<1:
        p.error("Benchmark budget must permit all eight QPUs to reach the stopping detector")
    from shutil import disk_usage
    if disk_usage(ROOT).free<25*1024**3:
        p.error("Insufficient free disk (<25 GiB) for safe exhaustive benchmark")
    rows=[]
    reference_hash=None
    for n in workers:
        run_id=f"{args.run_prefix}-{n}w"
        cmd=[sys.executable,str(ROOT/"scripts"/"run_rq1.py"),
            "--dataset",str(args.dataset),"--subset-mode","exhaustive",
            "--max-subset-size","8","--group-keys",args.groups,
            "--run-id",run_id,"--workers",str(n),
            "--budgets",str(args.budget),"--repeats",str(args.repeats),
            "--epsilons",args.epsilons,
            "--monitor-interval",str(args.monitor_interval)]
        print("Running:"," ".join(cmd),flush=True)
        subprocess.run(cmd,cwd=ROOT,check=True)
        namespace=ROOT/"results"/"rq1_exhaustive"/run_id
        local=ROOT/"outputs"/"rq1_exhaustive"/run_id
        config=json.loads((namespace/"manifest.json").read_text())
        samples=json.loads((namespace/"resource_summary.json").read_text())
        hash_now=digest(local/"observations.csv.gz")
        if reference_hash is None:
            reference_hash=hash_now
        elif hash_now!=reference_hash:
            raise AssertionError("Scientific observation hash changed with worker count")
        rows.append({
            "workers":n,"run_id":run_id,"groups":config["groups_evaluated"],
            "observations":config["observations"],"scientific_sha256":hash_now,
            "wall_seconds":samples["wall_seconds"],
            "observations_per_second":round(config["observations"]/samples["wall_seconds"],2),
            "average_job_cpu_cores":samples["job_cpu_cores_avg_sampled"],
            "peak_sampled_job_cpu_cores":samples["job_cpu_cores_peak_sampled"],
            "average_job_rss_mib":samples["job_rss_mib_avg_sampled"],
            "peak_sampled_job_rss_mib":samples["job_rss_mib_peak_sampled"],
            "average_host_cpu_pct":samples["host_cpu_percent_avg_sampled"],
            "peak_host_cpu_pct":samples["host_cpu_percent_peak_sampled"],
            "min_host_available_gib":samples["host_memory_available_gib_min_sampled"],
        })
    out=ROOT/"outputs"/"rq1_worker_benchmarks"/args.run_prefix
    out.mkdir(parents=True,exist_ok=True)
    with (out/"worker_comparison.csv").open("w",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
    print("Benchmark report:",out/"worker_comparison.csv",flush=True)
    for row in rows:
        print(json.dumps(row),flush=True)


if __name__=="__main__":
    main()
