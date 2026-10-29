#!/usr/bin/env python3
"""RQ1 reproducible shot-stream replay, analysis, resource telemetry and optional push."""
from __future__ import annotations
import argparse
import csv
import gzip
import json
import multiprocessing
import resource
import shutil
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from dstableshots.rq0_core import stable_seed, subsets, tvd
from dstableshots.rq0_data import NOISY_BACKENDS, fixture_groups, qsimbench_groups, references_and_counts
from dstableshots.rq0_resources import ResourceMonitor
from dstableshots.rq1_core import sample_stream, simulate_single, simulate_distributed
from dstableshots.rq1_report import analyze

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["split","algorithm","qubits","dataset_seed","subset","subset_size",
          "budget","repeat","epsilon","merger","method","shots","ideal_tvd",
          "success_at_0p05","stop_reason","per_device_shots","local_stopped",
          "global_delta","rounds"]


def args_parser():
    ap=argparse.ArgumentParser(description=__doc__)
    source=ap.add_mutually_exclusive_group(required=True)
    source.add_argument("--dataset",type=Path)
    source.add_argument("--fixture",type=Path)
    ap.add_argument("--run-id",required=True)
    ap.add_argument("--budgets",default="2000,10000,40000")
    ap.add_argument("--repeats",type=int,default=3)
    ap.add_argument("--epsilons",default="0.005,0.01")
    ap.add_argument("--subsets-per-size",type=int,default=4)
    ap.add_argument("--subset-mode",choices=("sampled","exhaustive"),default="sampled",
                    help="Exhaustive is a separate exploratory RQ1 subset-sensitivity campaign")
    ap.add_argument("--max-subset-size",type=int,default=8,
                    help="Exhaustive maximum number of QPUs, 2..8; full publication requires 8")
    ap.add_argument("--workers",type=int,default=4)
    ap.add_argument("--monitor-interval",type=float,default=2)
    ap.add_argument("--max-groups",type=int,help="smoke only")
    ap.add_argument("--group-keys",default=None,
                    help="Comma-delimited algorithm/qubits, e.g. ae/4,qft/14; smoke/benchmark only")
    ap.add_argument("--skip-circuit-check",action="store_true",help="smoke only")
    ap.add_argument("--random-seed",type=int,default=20261026)
    ap.add_argument("--split-seed",type=int,default=20261026)
    ap.add_argument("--publish",action="store_true")
    args=ap.parse_args()
    args.budgets=sorted(set(int(v) for v in args.budgets.split(",")))
    args.epsilons=sorted(set(float(v) for v in args.epsilons.split(",")))
    if args.workers<1 or args.workers>32 or args.repeats<1 or args.subsets_per_size<1:
        ap.error("Invalid worker/repeat/subset count")
    if args.monitor_interval<=0 or any(v<=0 for v in args.epsilons) or any(b<800 for b in args.budgets):
        ap.error("Invalid monitor/epsilon/budget parameter")
    if args.subset_mode=="exhaustive" and not 2<=args.max_subset_size<=8:
        ap.error("Exhaustive maximum subset size must be 2..8")
    if not args.run_id.replace("-","").replace("_","").isalnum():
        ap.error("Invalid run ID")
    if args.group_keys:
        items=[item.strip() for item in args.group_keys.split(",") if item.strip()]
        if not items or any("/" not in item for item in items) or len(items)!=len(set(items)):
            ap.error("Invalid or duplicated --group-keys")
        try:
            args.group_keys=frozenset((alg,int(n)) for alg,n in (item.rsplit("/",1) for item in items))
        except ValueError:
            ap.error("--group-keys must be algorithm/number pairs")
    if args.publish and (args.fixture or args.max_groups or args.group_keys or args.skip_circuit_check):
        ap.error("Cannot publish a fixture, truncated experiment or unverified circuits")
    if args.publish:
        frozen_common=(args.epsilons==[0.005,0.01] and args.repeats==3
                       and args.random_seed==20261026 and args.split_seed==20261026)
        if not frozen_common:
            ap.error("Publishing requires frozen epsilon, repeats and replay seeds")
        if args.subset_mode=="sampled":
            if args.budgets!=[2000,10000,40000] or args.subsets_per_size!=4:
                ap.error("Publishing sampled RQ1 requires original v1 budgets and subsets")
        elif args.budgets!=[10000,20000,40000,60000,80000,100000] or args.max_subset_size!=8:
            ap.error("Publishing exhaustive RQ1-E requires all six ceilings (10k to 100k) and subsets of sizes 2..8")
    return args


def selected_subsets(backends, alg, qubits, per_size):
    groups=[]
    for m in (2,3,4):
        choices=list(subsets(backends,m,m))
        ranked=sorted(choices,key=lambda group:(stable_seed("rq1-subset",alg,qubits,*group),group))
        groups.extend(sorted(ranked[:per_size]))
    return groups


def write_result(writer, split, alg, qubits, seed, subset, budget, repeat, epsilon,
                 merger, method, result, ideal):
    if result["shots"]>budget:
        raise AssertionError("Exceeded cost ceiling")
    p=result["estimate"]
    if len(p)!=len(ideal):
        raise AssertionError("Estimator/reference bit ordering or width mismatch")
    error=tvd(p,ideal)
    writer.writerow({
        "split":split,"algorithm":alg,"qubits":qubits,"dataset_seed":seed,
        "subset":"+".join(subset),"subset_size":len(subset),"budget":budget,
        "repeat":repeat,"epsilon":epsilon,"merger":merger,"method":method,
        "shots":result["shots"],"ideal_tvd":f"{error:.12g}",
        "success_at_0p05":int(error<=0.05),"stop_reason":result["stop_reason"],
        "per_device_shots":";".join(str(int(s)) for s in result["per_device_shots"]),
        "local_stopped":result["local_stopped"],
        "global_delta":"" if result["global_delta"] is None else f"{result['global_delta']:.12g}",
        "rounds":result["rounds"],
    })


def run_group(index, group, args, directory):
    start=time.process_time()
    alg,qubits=group["algorithm"],int(group["size"])
    if args.fixture:
        counts_by_seed,exact_by_seed=group["counts"],group["exact"]
        diag=group["reference_info"]
    else:
        counts_by_seed,exact_by_seed,ref=references_and_counts(
            args.dataset,group,verify_circuits=not args.skip_circuit_check)
        diag=ref["info"]
    shard=directory/"_parts"/f"group-{index:03d}.csv.gz"
    shard.parent.mkdir(parents=True,exist_ok=True)
    count_rows=0;count_subsets=0
    with gzip.open(shard,"wt",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=FIELDS)
        for seed,noisy in sorted(counts_by_seed.items()):
            if not args.fixture and set(noisy)!=set(NOISY_BACKENDS):
                raise ValueError("Missing noisy backends")
            ideal=exact_by_seed[seed]; names=tuple(sorted(noisy))
            selected=(list(subsets(names,2,args.max_subset_size))
                      if getattr(args,"subset_mode","sampled")=="exhaustive"
                      else selected_subsets(names,alg,qubits,args.subsets_per_size))
            count_subsets+=len(selected)
            split="validation" if stable_seed(args.split_seed,alg,qubits)%5==0 else "test"
            for budget in args.budgets:
                for repeat in range(args.repeats):
                    # Same per-QPU prefix is reused by every policy/subset.
                    # Never condition the streams on ideal output probabilities.
                    streams={b:sample_stream(noisy[b],budget,
                        stable_seed(args.random_seed,alg,qubits,seed,b,budget,repeat,"rq1")) for b in names}
                    for eps in args.epsilons:
                        for b in names:
                            for method,adaptive in (("F-single",False),("SS-single",True)):
                                result=simulate_single(streams[b],budget,eps,adaptive,outcomes=len(ideal))
                                write_result(writer,split,alg,qubits,seed,(b,),budget,
                                    repeat,eps,"single",method,result,ideal)
                                count_rows+=1
                    for subset in selected:
                        members=[streams[b] for b in subset]
                        for epsilon in args.epsilons:
                            for merger in ("uniform","consensus_frozen"):
                                for method in ("F","L","G","H"):
                                    result=simulate_distributed(
                                        members,budget,epsilon,method,merger,outcomes=len(ideal))
                                    write_result(writer,split,alg,qubits,seed,subset,budget,
                                        repeat,epsilon,merger,method,result,ideal)
                                    count_rows+=1
    usage=resource.getrusage(resource.RUSAGE_SELF)
    return {"index":index,"shard":str(shard),"algorithm":alg,"qubits":qubits,
            "rows":count_rows,"subsets":count_subsets,
            "seeds":len(counts_by_seed),"reference":diag,
            "cpu_seconds":time.process_time()-start,
            "peak_rss_mib":usage.ru_maxrss/1024.0}


def publish(directory):
    from dstableshots.git_publish import publish_results
    commit_sha=publish_results(
        ROOT,directory,commit_message=f"results(rq1): publish {directory.name}")
    print(f"Published: {directory.relative_to(ROOT)} at {commit_sha}",flush=True)


def main(args):
    # Fail before any expensive replay if the report module cannot import.
    # The previous benchmark was lost only at the final report import.
    if args.subset_mode=="exhaustive":
        from dstableshots.rq1_exhaustive_report import analyze_exhaustive
    namespace="rq1_exhaustive" if args.subset_mode=="exhaustive" else "rq1"
    local=ROOT/"outputs"/namespace/args.run_id
    published=ROOT/"results"/namespace/args.run_id
    if args.subset_mode=="exhaustive" and args.publish:
        free_gib=shutil.disk_usage(ROOT).free/(1024**3)
        if free_gib<25:
            raise RuntimeError(f"Refusing exhaustive run with only {free_gib:.1f} GiB free; need >=25 GiB")
    print(f"RQ1 subset mode: {args.subset_mode}; workers: {args.workers}; "
          f"max subset size: {args.max_subset_size}",flush=True)
    if local.exists() or published.exists():
        raise FileExistsError("Run ID already exists; choose a fresh name")
    local.mkdir(parents=True)
    published.mkdir(parents=True)
    cfg={"run_id":args.run_id,"utc_started":datetime.now(timezone.utc).isoformat(),
        "dataset_archive_commit":"90920baa018f408725bc58b1570199b163b90a06" if args.dataset else None,
        "source":"fixture" if args.fixture else "qsimbenchplusplus_mqt_4_14_cpu",
        "source_path":str((args.fixture or args.dataset).resolve()),
        "budgets":args.budgets,"repeats":args.repeats,"epsilons":args.epsilons,
        "subsets_per_size":args.subsets_per_size,"subset_mode":args.subset_mode,
        "max_subset_size":args.max_subset_size,
        "workers":args.workers,
        "monitor_interval_seconds":args.monitor_interval,"seed":args.random_seed,
        "split_seed":args.split_seed,
        "protocol":("protocols/RQ1_exhaustive_subsets_v1_1.md"
                    if args.subset_mode=="exhaustive" else "protocols/RQ1_v1.md"),
        "partial":bool(args.fixture or args.max_groups or args.group_keys),
        "group_keys":sorted(f"{a}/{n}" for a,n in args.group_keys) if args.group_keys else None,
        "circuit_check":not args.skip_circuit_check,
        "disclaimer":"Synthetic iid stream replay conditioned on recorded noisy counts; no real shot order"}
    (local/"manifest.json").write_text(json.dumps(cfg,indent=2))
    group_iter=fixture_groups(args.fixture) if args.fixture else qsimbench_groups(args.dataset,args.max_groups)
    if args.group_keys:
        group_iter=(g for g in group_iter if (g["algorithm"],int(g["size"])) in args.group_keys)
    monitor=ResourceMonitor(interval=args.monitor_interval).start()
    cpu_started=time.process_time();done=[]
    def collect(item):
        done.append(item)
        monitor.record_worker(item["cpu_seconds"],item["peak_rss_mib"])
        print(f"[{len(done)}] {item['algorithm']}/{item['qubits']} rows={item['rows']}",flush=True)
    try:
        if args.workers==1:
            for i,group in enumerate(group_iter):
                collect(run_group(i,group,args,local))
        else:
            with ProcessPoolExecutor(max_workers=args.workers,
                    mp_context=multiprocessing.get_context("spawn")) as pool:
                pending=[]
                for i,group in enumerate(group_iter):
                    pending.append(pool.submit(run_group,i,group,args,local))
                    if len(pending)>=args.workers*2:
                        collect(pending.pop(0).result())
                for future in pending:
                    collect(future.result())
    except BaseException:
        monitor.finish(local,parent_cpu_seconds=time.process_time()-cpu_started,
                       parallel_workers=args.workers)
        raise
    by_index=sorted(done,key=lambda x:x["index"])
    if not by_index:
        raise RuntimeError("No workloads processed")
    nrows=sum(x["rows"] for x in by_index)
    if args.publish:
        expected_groups=88
        subset_count=(sum(1 for _ in subsets(NOISY_BACKENDS,2,args.max_subset_size))
                      if args.subset_mode=="exhaustive" else args.subsets_per_size*3)
        expected_rows=expected_groups*5*len(args.budgets)*args.repeats*len(args.epsilons)*(
            8*2 + subset_count*2*4)
        if len(by_index)!=expected_groups or nrows!=expected_rows:
            raise RuntimeError(f"Incomplete RQ1 coverage; groups {len(by_index)} != 88, rows {nrows} != {expected_rows}")
    combined=local/"observations.csv.gz"
    with gzip.open(combined,"wt",newline="",encoding="utf-8") as f:
        csv.writer(f).writerow(FIELDS)
    with combined.open("ab") as dest:
        for row in by_index:
            shard=Path(row["shard"])
            with shard.open("rb") as source:
                shutil.copyfileobj(source,dest)
            shard.unlink()
    shutil.rmtree(local/"_parts",ignore_errors=True)
    (local/"reference_diagnostics.json").write_text(json.dumps([
        {"algorithm":x["algorithm"],"qubits":x["qubits"],**x["reference"]}
        for x in by_index],indent=2))
    cfg.update({"utc_finished":datetime.now(timezone.utc).isoformat(),
                "groups_evaluated":len(by_index),"observations":nrows,
                "selected_subsets_per_seed":(
                    by_index[0]["subsets"]//by_index[0]["seeds"]
                    if args.subset_mode=="exhaustive" else args.subsets_per_size*3)})
    (local/"manifest.json").write_text(json.dumps(cfg,indent=2))
    try:
        if args.subset_mode=="exhaustive":
            analyze_exhaustive(local,published)
        else:
            analyze(local,published)
    except BaseException:
        # Keep telemetry even if postprocessing fails. Existing raw streams,
        # manifest and compact partial output remain available for recovery.
        monitor.finish(local,parent_cpu_seconds=time.process_time()-cpu_started,
                       parallel_workers=args.workers)
        raise
    resources=monitor.finish(published,parent_cpu_seconds=time.process_time()-cpu_started,
                             parallel_workers=args.workers)
    with (published/"REPORT.md").open("a",encoding="utf-8") as f:
        f.write(f"\n## CPU and RAM instrumentation\n\n"
                f"- Workers: {args.workers}; wall duration: {resources['wall_seconds']} s.\n"
                f"- Sampled average/peak job CPU: {resources['job_cpu_cores_avg_sampled']}/"
                f"{resources['job_cpu_cores_peak_sampled']} cores.\n"
                f"- Sampled average/peak job RSS: {resources['job_rss_mib_avg_sampled']}/"
                f"{resources['job_rss_mib_peak_sampled']} MiB.\n"
                f"- Host CPU busy average/peak: {resources['host_cpu_percent_avg_sampled']}/"
                f"{resources['host_cpu_percent_peak_sampled']}%.\n"
                f"- Minimum host available memory: {resources['host_memory_available_gib_min_sampled']} GiB.\n"
                "- Profiling only; CPU time and RAM are not fidelity-cost objectives.\n")
    print(f"Complete: {nrows} rows; results: {published}",flush=True)
    if args.publish:
        publish(published)
    if args.dataset:
        # Preserve original frozen RQ1 science; transport all resulting raw
        # outputs only after analysis and successful completion.
        from dstableshots.raw_archive import archive_and_publish
        package,sha=archive_and_publish(ROOT,local,
            "rq1e" if args.subset_mode=="exhaustive" else "rq1",args.run_id)
        print(f"RQ1 raw archive pushed to main: {package} {sha}",flush=True)

if __name__=="__main__":
    main(args_parser())
