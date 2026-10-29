#!/usr/bin/env python3
"""Plan/resume a complete RQ2 design with audited, Git-published raw shards.

PLAN ONLY by default. --execute runs at most one new shard unless
--max-new-shards is explicitly changed. No PRs or GitHub Actions.
"""
from __future__ import annotations
import argparse
import fcntl
import json
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from dstableshots.raw_archive import archive_and_publish, sha256_file, verify_archive
from dstableshots.rq2_audit import audit_run

ROOT=Path(__file__).resolve().parents[1]
SOURCE_COMMIT="90920baa018f408725bc58b1570199b163b90a06"
CODE_PATHS=(
    "scripts/run_rq2.py","scripts/run_rq2_campaign.py",
    "src/dstableshots/rq2_core.py","src/dstableshots/rq2_audit.py",
    "src/dstableshots/rq1_core.py","src/dstableshots/rq0_core.py",
    "src/dstableshots/rq0_data.py","src/dstableshots/raw_archive.py",
    "src/dstableshots/git_publish.py",
)
SAFE_ID=re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,60}$")


def git(*args,check=True):
    cmd=["git",*args]
    process=subprocess.run(cmd,cwd=ROOT,text=True,capture_output=True)
    if check and process.returncode:
        raise RuntimeError("git command failed: "+" ".join(cmd)+": "+
                           (process.stderr or process.stdout).strip())
    return process


@dataclass(frozen=True)
class Task:
    group: int
    start: int
    count: int
    run_id: str


def configuration(args):
    return dict(campaign_id=args.campaign_id,dataset=str(args.dataset.resolve()),
        source_commit=SOURCE_COMMIT,
        group_start=args.group_start,group_stop=args.group_stop,
        subset_start=args.subset_start,subset_stop=args.subset_stop,
        chunk_size=args.chunk_size,
        budgets=sorted({int(x) for x in args.budgets.split(",")}),
        repeats=args.repeats,
        epsilons=sorted({float(x) for x in args.epsilons.split(",")}),
        patience=sorted({int(x) for x in args.patience.split(",")}),
        mergers=["uniform","consensus_frozen"],
        policies=["static_uniform","static_pilot","DSS_HA","VAR_HA"],
        seed=args.seed,record_traces=bool(args.record_traces))


def validate_configuration(config):
    if not SAFE_ID.fullmatch(config["campaign_id"]):
        raise ValueError("Unsafe campaign ID")
    if not 0<=config["group_start"]<config["group_stop"]<=88:
        raise ValueError("Group interval must be within [0,88)")
    if not 0<=config["subset_start"]<config["subset_stop"]<=255:
        raise ValueError("Subset interval must be within [0,255)")
    if not 1<=config["chunk_size"]<=255 or config["repeats"]<1:
        raise ValueError("Invalid chunk or repeats")
    if not config["budgets"] or any(b<10000 or b%50 for b in config["budgets"]):
        raise ValueError("Invalid shot budgets")
    if not config["epsilons"] or min(config["epsilons"])<=0:
        raise ValueError("Invalid epsilons")
    if not config["patience"] or min(config["patience"])<1:
        raise ValueError("Invalid patience values")


def tasks(config):
    return [Task(group,start,min(start+config["chunk_size"],
                     config["subset_stop"])-start,
                f'{config["campaign_id"]}-g{group:03d}-s{start:03d}-'
                f'{min(start+config["chunk_size"],config["subset_stop"]):03d}')
            for group in range(config["group_start"],config["group_stop"])
            for start in range(config["subset_start"],
                               config["subset_stop"],config["chunk_size"])]


def expected_rows(config,task):
    # Exhaustive subset indices 0..7 are singleton controls, 8..254
    # use all four allocation policies.
    policies=sum(1 if i<8 else 4
                 for i in range(task.start,task.start+task.count))
    return (policies*5*len(config["budgets"])*config["repeats"]*
            len(config["mergers"])*
            (1+len(config["epsilons"])*len(config["patience"])))


def validate_manifest(meta,config,task):
    values=dict(run_id=task.run_id,group_index=task.group,
        subset_start=task.start,subset_count=task.count,
        subset_end_exclusive=task.start+task.count,
        source_commit=SOURCE_COMMIT,source_qpus=8,
        selected_subsets=task.count,source_seeds_evaluated=5,
        groups_evaluated=1,
        budgets=config["budgets"],repeats=config["repeats"],
        epsilons=config["epsilons"],patience=config["patience"],
        mergers=config["mergers"],policies=config["policies"],
        seed=config["seed"],record_traces=config["record_traces"],
        observations=expected_rows(config,task),status="complete")
    for name,value in values.items():
        if meta.get(name)!=value:
            raise ValueError(
                f"{task.run_id}: manifest {name}: {meta.get(name)!r} != {value!r}")


def remote_synced():
    remote=git("ls-remote","origin","refs/heads/main").stdout.strip().split()
    if len(remote)<2:
        raise RuntimeError("Cannot inspect origin/main")
    return remote[0]==git("rev-parse","HEAD").stdout.strip()


def preflight():
    if git("symbolic-ref","--short","HEAD").stdout.strip()!="main":
        raise RuntimeError("Campaign must execute on main")
    if git("status","--porcelain","--untracked-files=no").stdout.strip():
        raise RuntimeError("Tracked Git modifications/staging; refuse automatic publish")
    if not remote_synced():
        raise RuntimeError(
            "Local main and origin/main differ. Pull or safely push the "+
            "existing local archive commit before resuming; never rerun a completed shard.")


def committed_archive(relative):
    # No guessing from just a local untracked directory.
    found=git("cat-file","-e",
              "HEAD:"+relative.as_posix()+"/archive_index.json",check=False)
    return found.returncode==0


def verify_sources(package,output):
    if not output.exists():
        return
    for item in package["original_files"]:
        file=output/item["path"]
        if not file.is_file() or file.stat().st_size!=item["bytes"]:
            raise ValueError("Local output missing/changed: "+str(file))
        if sha256_file(file)!=item["sha256"]:
            raise ValueError("Local raw observations changed: "+str(file))


def execute_task(config,task):
    output=ROOT/"outputs"/"rq2"/task.run_id
    archive=ROOT/"results"/"raw_archive"/"rq2"/task.run_id
    relative=archive.relative_to(ROOT)
    if archive.exists():
        package=verify_archive(archive)
        validate_manifest(package["source_manifest"],config,task)
        verify_sources(package,output)
        if output.exists():
            validate_manifest(json.loads((output/"manifest.json").read_text()),
                              config,task)
            audit_run(output)
        if committed_archive(relative):
            if not remote_synced():
                raise RuntimeError("Archive committed locally but not on remote; push main")
            return "verified-existing"
        from dstableshots.git_publish import publish_results
        publish_results(ROOT,archive,
            commit_message=f"raw(rq2): recover {task.run_id}")
        if not remote_synced() or not committed_archive(relative):
            raise RuntimeError("Recovered archive not verified on main")
        return "recovered-archive"
    if output.exists():
        meta=json.loads((output/"manifest.json").read_text())
        validate_manifest(meta,config,task)
        audit_run(output)
        archive_and_publish(ROOT,output,"rq2",task.run_id)
        if not remote_synced() or not committed_archive(relative):
            raise RuntimeError("Recovered raw source not verified on main")
        return "recovered-output"
    command=[sys.executable,"-u",str(ROOT/"scripts"/"run_rq2.py"),
        "--dataset",config["dataset"],"--run-id",task.run_id,
        "--group-index",str(task.group),"--subset-start",str(task.start),
        "--subset-count",str(task.count),
        "--budgets",",".join(map(str,config["budgets"])),
        "--repeats",str(config["repeats"]),
        "--epsilons",",".join(map(str,config["epsilons"])),
        "--patience",",".join(map(str,config["patience"])),
        "--mergers",",".join(config["mergers"]),
        "--policies",",".join(config["policies"]),
        "--seed",str(config["seed"])]
    if config["record_traces"]:
        command.append("--record-traces")
    print("EXECUTING",task.run_id,flush=True)
    subprocess.run(command,cwd=ROOT,check=True)
    validate_manifest(json.loads((output/"manifest.json").read_text()),
                      config,task)
    audit_run(output)
    if not archive.exists() or not committed_archive(relative) or not remote_synced():
        raise RuntimeError("Shard completed but raw archive not pushed to main")
    return "completed-and-pushed"


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--dataset",type=Path,required=True)
    p.add_argument("--campaign-id",required=True)
    p.add_argument("--group-start",type=int,default=0)
    p.add_argument("--group-stop",type=int,default=88)
    p.add_argument("--subset-start",type=int,default=0)
    p.add_argument("--subset-stop",type=int,default=255)
    p.add_argument("--chunk-size",type=int,default=16)
    p.add_argument("--budgets",default="10000,20000,40000,60000")
    p.add_argument("--repeats",type=int,default=3)
    p.add_argument("--epsilons",default="0.005,0.01")
    p.add_argument("--patience",default="3,5")
    p.add_argument("--seed",type=int,default=20261029)
    p.add_argument("--record-traces",action="store_true")
    p.add_argument("--execute",action="store_true",
                   help="Required to run real-source experiments and publish")
    p.add_argument("--max-new-shards",type=int,default=1,
                   help="Default one new/recovered shard; 0 means ALL remaining")
    args=p.parse_args()
    config=configuration(args)
    validate_configuration(config)
    if args.max_new_shards<0:p.error("Invalid max-new-shards")
    plan=tasks(config)
    print(json.dumps(dict(campaign_id=config["campaign_id"],
        mode=("EXECUTE" if args.execute else "PLAN-ONLY"),
        number_of_shards=len(plan),
        expected_total_observations=sum(expected_rows(config,t) for t in plan),
        first=vars(plan[0]),last=vars(plan[-1]),
        max_new_shards=args.max_new_shards),indent=2),flush=True)
    if not args.execute:
        return
    preflight()
    if not args.dataset.is_dir():
        raise FileNotFoundError(args.dataset)
    folder=ROOT/"outputs"/"rq2_campaigns"/config["campaign_id"]
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/"runner.lock").open("w") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("This campaign is already executing") from exc
        fingerprint=dict(design=config,code_blobs={
            path:git("rev-parse","HEAD:"+path).stdout.strip()
            for path in CODE_PATHS})
        manifest=folder/"plan.json"
        if manifest.exists():
            if json.loads(manifest.read_text())!=fingerprint:
                raise RuntimeError(
                    "Existing campaign ID has different protocol grid or source code")
        else:
            manifest.write_text(json.dumps(fingerprint,indent=2)+"\n")
        processed=0
        skipped=0
        journal=folder/"progress.jsonl"
        for task in plan:
            if args.max_new_shards and processed>=args.max_new_shards:
                break
            preflight()
            try:
                status=execute_task(config,task)
            except Exception as exc:
                with journal.open("a") as file:
                    file.write(json.dumps(dict(task=vars(task),
                                   status="FAILED",error=str(exc)))+"\n")
                raise
            with journal.open("a") as file:
                file.write(json.dumps(dict(task=vars(task),status=status,
                    observations=expected_rows(config,task)))+"\n")
            if status=="verified-existing":skipped+=1
            else:processed+=1
            print(f"{task.run_id}: {status}; new/recovered={processed}, "
                  f"verified-existing={skipped}",flush=True)
        print(json.dumps(dict(new_or_recovered=processed,
            skipped=skipped,total_planned=len(plan),
            progress=str(journal)),indent=2),flush=True)


if __name__=="__main__":
    main()
