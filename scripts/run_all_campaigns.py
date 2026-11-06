#!/usr/bin/env python3
"""Plan and execute full RQ0 v2 + independent RQ2 confirmation campaigns.

PLAN-ONLY by default. --execute and --max-new-shards 0 process all remaining
shards in stage order. Each audited raw archive is committed/pushed on main
with a percentage as the very first commit-subject token. No live hardware.
"""
from __future__ import annotations

import argparse
import csv
import fcntl
import gzip
import hashlib
import json
import shutil
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from dstableshots.raw_archive import archive_raw, verify_archive, sha256_file
from dstableshots.rq2_audit import audit_run
from dstableshots.git_publish import publish_results
from dstableshots.rq0_core import stable_seed

ROOT = Path(__file__).resolve().parents[1]
PINNED = "90920baa018f408725bc58b1570199b163b90a06"
RQ0_BUDGETS = (10000, 20000, 40000, 60000, 80000, 100000)
CONFIRM_BUDGETS = RQ0_BUDGETS
RQ0_EXPECTED_PER_GROUP = 178560
CONFIRM_EXPECTED_TOTAL = 31553280
VALID_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,48}$")
CODE_FILES = (
    "scripts/run_all_campaigns.py", "scripts/run_rq0.py", "scripts/run_rq2.py",
    "scripts/analyze_all_campaigns.py",
    "src/dstableshots/rq0_core.py", "src/dstableshots/rq0_data.py",
    "src/dstableshots/rq1_core.py", "src/dstableshots/rq2_core.py",
    "src/dstableshots/rq2_audit.py", "src/dstableshots/raw_archive.py",
    "src/dstableshots/git_publish.py",
    "protocols/RQ0_exhaustive_v2.md",
    "protocols/RQ2_LOCAL_INFORMATION_CONFIRMATION_v1.md",
)


def git(*args, check=True):
    p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)
    if check and p.returncode:
        raise RuntimeError("git " + " ".join(args) + ": " +
                           (p.stderr or p.stdout).strip())
    return p


def preflight():
    if git("symbolic-ref", "--short", "HEAD").stdout.strip() != "main":
        raise RuntimeError("Automatic publication requires checked-out main")
    if git("status", "--porcelain", "--untracked-files=no").stdout.strip():
        raise RuntimeError("Tracked worktree has modifications: do not publish")
    remote = git("ls-remote", "origin", "refs/heads/main").stdout.strip().split()
    local = git("rev-parse", "HEAD").stdout.strip()
    if not remote or remote[0] != local:
        raise RuntimeError("Local main must exactly match origin/main; "
                           "pull or safely push outstanding result commits")


def verify_provenance(args):
    """Fail closed on unregistered/reused source; independent origin is attested."""
    if not args.confirmation_dataset or not args.confirmation_provenance:
        raise ValueError("Independent confirmation requires BOTH a new dataset "
                         "and its explicit provenance JSON")
    dataset = args.confirmation_dataset.resolve()
    if not dataset.is_dir():
        raise FileNotFoundError(dataset)
    if dataset == args.rq0_dataset.resolve():
        raise ValueError("Confirmation may not reuse the inspected RQ0 source")
    for name in ("tables/runs", "tables/counts_long", "artifacts/runs"):
        if not (dataset / name).is_dir():
            raise ValueError("New source lacks QSimBench++ directory: " + name)
    provenance = json.loads(args.confirmation_provenance.read_text())
    required = {
        "independent_new_campaign": True,
        "different_logical_circuits_or_noise": True,
        "algorithm_size_groups": 88, "seeds_per_group": 5,
        "noisy_backends": 8,
    }
    for key, expected in required.items():
        if provenance.get(key) != expected:
            raise ValueError(f"Confirmation provenance {key!r} must be {expected!r}")
    source_id = provenance.get("source_id")
    if not isinstance(source_id, str) or not re.fullmatch(r"[0-9a-f]{40,64}", source_id):
        raise ValueError("New source_id must be a pinned 40-64 digit lowercase hex ID")
    if source_id == PINNED:
        raise ValueError("The inspected archive is not independent confirmation")
    if not provenance.get("generation_details") or not provenance.get("reference_provenance"):
        raise ValueError("Document actual independent circuit/noise generation "
                         "and noiseless reference provenance")
    return {"source_id": source_id,
            "provenance_sha256": sha256_file(args.confirmation_provenance),
            "provenance": provenance, "dataset": str(dataset)}


@dataclass(frozen=True)
class Shard:
    stage: str
    group: int
    start: int
    end: int
    index: int
    count: int
    campaign_id: str

    @property
    def run_id(self):
        if self.stage == "rq0":
            return f"{self.campaign_id}-r0-g{self.group:03d}"
        return f"{self.campaign_id}-cf-g{self.group:03d}-s{self.start:03d}-{self.end:03d}"

    @property
    def rq(self):
        return "rq0e" if self.stage == "rq0" else "confirmation"

    @property
    def pct(self):
        return 100.0 * (self.index + 1) / self.count

    @property
    def prefix(self):
        tag = "RQ0v2" if self.stage == "rq0" else "Confirmation"
        return f"[{self.pct:06.2f}% {tag}]"


def plan(campaign_id, chunk_size=16):
    a = [Shard("rq0", g, 0, 247, g, 88, campaign_id) for g in range(88)]
    b0 = [(g, start, min(255, start + chunk_size))
          for g in range(88) for start in range(0, 255, chunk_size)]
    b = [Shard("confirmation", g, start, stop, i, len(b0), campaign_id)
         for i, (g, start, stop) in enumerate(b0)]
    assert len(b) == 88 * 16 and len(a) == 88
    return a, b


def expected_confirmation_rows(shard):
    policies = sum(1 if i < 8 else 4 for i in range(shard.start, shard.end))
    return policies * 5 * len(CONFIRM_BUDGETS) * 3 * 2 * 2


def output_path(shard):
    return ROOT / "outputs" / ("rq0" if shard.stage == "rq0" else "confirmation") / shard.run_id


def archive_path(shard):
    return ROOT / "results" / "raw_archive" / shard.rq / shard.run_id


def published(shard):
    relative = archive_path(shard).relative_to(ROOT) / "archive_index.json"
    return git("cat-file", "-e", "HEAD:" + relative.as_posix(), check=False).returncode == 0


def validate_output(shard, output, source_id):
    manifest = json.loads((output / "manifest.json").read_text())
    if manifest.get("run_id") != shard.run_id:
        raise ValueError("Shard identity mismatch")
    if manifest.get("source_commit", manifest.get("dataset_archive_commit")) != source_id:
        raise ValueError("Wrong pinned source for completed shard")
    if shard.stage == "rq0":
        exact = {
            "study": "v2", "status": "complete",
            "group_index": shard.group, "groups_evaluated": 1,
            "scenarios": 5 * 247 * 2 * 6 * 3,
            "observations": RQ0_EXPECTED_PER_GROUP,
            "min_subset": 2, "max_subset": 8,
            "budgets": list(RQ0_BUDGETS), "repeats": 3,
            "lambda_consensus": 5.0, "shrinkage": 0.5,
        }
        for key, value in exact.items():
            if manifest.get(key) != value:
                raise ValueError(f"RQ0 shard {shard.run_id}: {key} mismatch")
        # The frozen RQ0 runner stores scenario and total observation counts,
        # but not a separate singleton count. Reconstruct it without changing
        # the already completed shard's manifest or source measurements.
        inferred_singles = manifest["observations"] - 4 * manifest["scenarios"]
        if inferred_singles != 5 * 8 * 6 * 3:
            raise ValueError(f"RQ0 shard {shard.run_id}: inferred singleton count "
                             f"{inferred_singles} != 720")
        if ("single_observations" in manifest and
                manifest["single_observations"] != inferred_singles):
            raise ValueError("RQ0 singleton count conflicts with manifest")
        audit_rq0_rows(output / "observations.csv.gz", shard)
    else:
        if not manifest.get("independent_confirmation"):
            raise ValueError("Cannot publish RQ2 historical replay as confirmation")
        expected = {
            "status": "complete", "source_seeds_evaluated": 5,
            "group_index": shard.group,
            "subset_start": shard.start, "subset_end_exclusive": shard.end,
            "subset_count": shard.end - shard.start, "selected_subsets": shard.end - shard.start,
            "source_qpus": 8, "groups_evaluated": 1,
            "budgets": list(CONFIRM_BUDGETS), "repeats": 3,
            "epsilons": [0.005], "patience": [3],
            "mergers": ["uniform", "consensus_frozen"],
            "policies": ["static_uniform", "static_pilot", "DSS_HA", "VAR_HA"],
            "observations": expected_confirmation_rows(shard),
        }
        for key, value in expected.items():
            if manifest.get(key) != value:
                raise ValueError(f"Confirmation {shard.run_id}: {key} mismatch")
        audit_run(output)
    return manifest


def audit_rq0_rows(csvpath, shard):
    """Stream-check records, aggregate shot accounts, subset coverage and uniqueness."""
    rows = singles = 0
    subsets = set()
    keys = set()
    with gzip.open(csvpath, "rt", newline="") as f:
        for r in csv.DictReader(f):
            rows += 1
            if r["subset_size"] == "1":
                singles += 1
                if r["policy"] != "single":
                    raise ValueError("Unexpected singleton policy")
            else:
                subsets.add(r["subset"])
                if r["policy"] not in ("uniform","pool","consensus","robust_consensus"):
                    raise ValueError("Unexpected aggregation method")
            if not 0 <= float(r["ideal_tvd"]) <= 1:
                raise ValueError("Invalid ideal TVD")
            if int(r["budget"]) not in RQ0_BUDGETS:
                raise ValueError("Wrong total-shot ceiling")
            key = (r["algorithm"],r["qubits"],r["dataset_seed"],r["subset"],
                   r["allocation"],r["budget"],r["repeat"],r["policy"])
            if key in keys:
                raise ValueError("Duplicate RQ0 record")
            keys.add(key)
    if (rows != RQ0_EXPECTED_PER_GROUP or singles != 720
            or len(subsets) != 247 or len(keys) != rows):
        raise ValueError(f"RQ0 coverage failed: {rows} rows, {singles} "
                         f"singleton controls, {len(subsets)} subsets")
    return rows


def execute_source(shard, args, source_id):
    output = output_path(shard)
    if output.exists():
        return validate_output(shard, output, source_id)
    if shard.stage == "rq0":
        command = [
            sys.executable,"-u",str(ROOT/"scripts/run_rq0.py"),
            "--study","v2","--dataset",str(args.rq0_dataset),
            "--run-id",shard.run_id,"--group-index",str(shard.group),
            "--defer-publish","--workers","1","--min-subset","2",
            "--max-subset","8","--budgets",",".join(map(str,RQ0_BUDGETS)),
            "--repeats","3", "--lambda-consensus","5", "--shrinkage","0.5",
            "--random-seed","20261026","--split-seed","20261026",
        ]
    else:
        command = [
            sys.executable,"-u",str(ROOT/"scripts/run_rq2.py"),
            "--dataset",str(args.confirmation_dataset),"--run-id",shard.run_id,
            "--group-index",str(shard.group),
            "--subset-start",str(shard.start),
            "--subset-count",str(shard.end-shard.start),
            "--budgets",",".join(map(str,CONFIRM_BUDGETS)), "--repeats","3",
            "--epsilons","0.005", "--patience","3",
            "--mergers","uniform,consensus_frozen",
            "--policies","static_uniform,static_pilot,DSS_HA,VAR_HA",
            "--seed","20261106","--split-seed","20261107",
            "--independent-confirmation","--source-id",source_id,
            "--defer-publish",
        ]
    print(f"{shard.prefix} executing {shard.run_id}",flush=True)
    subprocess.run(command,cwd=ROOT,check=True)
    return validate_output(shard, output, source_id)


def publish_shard(shard, args, source_id):
    output = output_path(shard)
    archive = archive_path(shard)
    if archive.exists():
        package = verify_archive(archive)
        if package["source_manifest"]["run_id"] != shard.run_id:
            raise ValueError("Archive has incorrect run ID")
        if (package["source_manifest"].get("source_commit",
                 package["source_manifest"].get("dataset_archive_commit")) != source_id):
            raise ValueError("Archive has incorrect source provenance")
        if not output.exists():
            # Rehydrate retained raw shard bytes from the verified Git archive,
            # rather than requiring re-execution to generate the final report.
            output.mkdir(parents=True)
            verify_archive(archive,destination=output)
        validate_output(shard,output,source_id)
        if published(shard):
            preflight()
            return "verified-existing"
    else:
        execute_source(shard, args, source_id)
        archive = archive_raw(ROOT,output,shard.rq,shard.run_id)
        verify_archive(archive)
    preflight()
    publish_results(ROOT, archive,
        commit_message=f"{shard.prefix} raw({shard.rq}): verified {shard.run_id}")
    preflight()
    if not published(shard):
        raise RuntimeError("Archive Git commit missing after publication")
    return "audited-pushed"


def finish_stage(shards, args, stage):
    stage_path = ROOT / "results" / ("rq0" if stage == "rq0" else "confirmation") / args.campaign_id
    if (stage_path / "REPORT.md").exists():
        artifact=(stage_path / "REPORT.md").relative_to(ROOT).as_posix()
        if git("cat-file","-e","HEAD:"+artifact,check=False).returncode==0:
            preflight()
            return
        preflight()
        publish_results(ROOT,stage_path,
            commit_message=f"[100.00% {'RQ0v2' if stage=='rq0' else 'Confirmation'}] "
                           f"results: recover complete {stage} report {args.campaign_id}")
        preflight()
        return
    for shard in shards:
        if not archive_path(shard).exists() or not published(shard):
            raise RuntimeError("Cannot finalize a partial stage")
        if not output_path(shard).exists():
            raise RuntimeError("Final analysis needs locally retained raw shard outputs: " +
                               str(output_path(shard)))
    preflight()
    command = [
        sys.executable, "-u", str(ROOT / "scripts/analyze_all_campaigns.py"),
        "--stage",stage,"--campaign-id",args.campaign_id
    ]
    subprocess.run(command,cwd=ROOT,check=True)
    if stage == "confirmation":
        # Publish the attestation along with the scientific report.
        shutil.copyfile(args.confirmation_provenance,
                        stage_path / "source_provenance.json")
    from dstableshots.git_publish import publish_results
    publish_results(ROOT,stage_path,
        commit_message=f"[100.00% {'RQ0v2' if stage=='rq0' else 'Confirmation'}] "
                       f"results: verified full {stage} analysis {args.campaign_id}")
    preflight()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rq0-dataset",type=Path,required=True)
    p.add_argument("--confirmation-dataset",type=Path)
    p.add_argument("--confirmation-provenance",type=Path)
    p.add_argument("--campaign-id",default="dss-full-20261106")
    p.add_argument("--stage",choices=("rq0","confirmation","both"),default="both")
    p.add_argument("--execute",action="store_true",
                   help="Without this flag, only show the plan")
    p.add_argument("--max-new-shards",type=int,default=1,
                   help="Default 1; 0 means all remaining shards")
    p.add_argument("--chunk-size",type=int,default=16,
                   help="Confirmation subset shard width; frozen at 16 for full runs")
    args=p.parse_args()
    if not VALID_NAME.fullmatch(args.campaign_id) or args.max_new_shards < 0:
        p.error("Invalid campaign id or max-new-shards")
    if args.chunk_size != 16:
        p.error("The registered full confirmation design requires 16-subset shards")
    rq0,confirm=plan(args.campaign_id,args.chunk_size)
    stages=([("rq0",rq0)] if args.stage=="rq0" else
            [("confirmation",confirm)] if args.stage=="confirmation" else
            [("rq0",rq0),("confirmation",confirm)])
    print(json.dumps({
        "mode":"EXECUTE" if args.execute else "PLAN ONLY",
        "stages":[dict(stage=name,shards=len(tasks),
                       projected_rows=(15713280 if name=="rq0" else CONFIRM_EXPECTED_TOTAL))
                  for name,tasks in stages],
        "commit_prefix_example":"[01.14% RQ0v2] raw(rq0e): verified ...",
        "max_new_shards":args.max_new_shards,
        "confirmation_requires_distinct_new_data":True,
    },indent=2),flush=True)
    if not args.execute:
        return
    if not args.rq0_dataset.is_dir():
        raise FileNotFoundError(args.rq0_dataset)
    # Fail early rather than running a massive archival campaign with untested code.
    subprocess.run([sys.executable,"-m","pytest","-q",
                    "tests/test_all_campaigns.py",
                    "tests/test_rq0_exhaustive.py",
                    "tests/test_rq0_manifest_recovery.py",
                    "tests/test_rq0_core.py",
                    "tests/test_rq2_core.py"],cwd=ROOT,check=True)
    independent=None
    if args.stage in ("confirmation","both"):
        independent=verify_provenance(args)
    preflight()
    folder=ROOT/"outputs"/"dss_campaigns"/args.campaign_id
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/"runner.lock").open("w") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("Another campaign process owns this lock") from exc
        source_ids={"rq0":PINNED}
        if independent:
            source_ids["confirmation"]=independent["source_id"]
        fingerprints={
            "code_blobs":{name:git("rev-parse","HEAD:"+name).stdout.strip()
                          for name in CODE_FILES},
            "rq0_source":str(args.rq0_dataset.resolve()),
            "campaign_id":args.campaign_id,
            "confirmation_source_id":None if not independent else independent["source_id"],
            "confirmation_provenance_sha256":None if not independent
                                            else independent["provenance_sha256"],
        }
        planfile=folder/"plan.json"
        if planfile.exists():
            old=json.loads(planfile.read_text())
            # Permit explicitly adding fresh independent confirmation to an
            # initially RQ0-only campaign without changing its code/source.
            for key in ("rq0_source","campaign_id"):
                if old[key]!=fingerprints[key]:
                    raise RuntimeError("Existing campaign uses different frozen source or ID")
            if old["code_blobs"]!=fingerprints["code_blobs"]:
                changed={k for k in set(old["code_blobs"]) |
                         set(fingerprints["code_blobs"])
                         if old["code_blobs"].get(k)!=fingerprints["code_blobs"].get(k)}
                # One-time audit-only repair for the first-shard RQ0 manifest
                # bug, *before any archived shard has been published*.
                # No scientific runner, analysis, or data-source code changes.
                archive_found=any(
                    root.exists() and any(
                        child.is_dir() and
                        child.name.startswith(args.campaign_id+"-")
                        for child in root.iterdir())
                    for root in (ROOT/"results/raw_archive/rq0e",
                                 ROOT/"results/raw_archive/confirmation"))
                existing_journal=folder/"progress.jsonl"
                successful_progress=(existing_journal.exists() and any(
                    json.loads(line).get("outcome") in
                    ("audited-pushed","verified-existing")
                    for line in existing_journal.read_text().splitlines()
                    if line.strip()))
                if (changed!={"scripts/run_all_campaigns.py"} or
                        archive_found or successful_progress):
                    raise RuntimeError(
                        "Campaign code changed after registration. Refusing to "
                        "modify the frozen fingerprint; check archived shards.")
                with (folder/"audit_repair_history.jsonl").open("a") as log:
                    log.write(json.dumps({
                        "reason":"RQ0 v2 singleton field audit bug (no change to "
                                 "runner, algorithm or source data)",
                        "changed_code_paths":sorted(changed),
                        "original_code_blobs":{k:old["code_blobs"].get(k)
                                               for k in changed},
                        "corrected_code_blobs":{k:fingerprints["code_blobs"].get(k)
                                                for k in changed}
                    },sort_keys=True)+"\n")
                print("AUDIT-ONLY FINGERPRINT REPAIR: no archived or published "
                      "shards; reusing completed local RQ0 output",flush=True)
            if not independent and old.get("confirmation_source_id"):
                # A later RQ0-only verification must not drop the already
                # registered fresh confirmation source from the plan.
                fingerprints["confirmation_source_id"]=old["confirmation_source_id"]
                fingerprints["confirmation_provenance_sha256"]=old["confirmation_provenance_sha256"]
            if old.get("confirmation_source_id") and old.get("confirmation_source_id")!=fingerprints["confirmation_source_id"]:
                raise RuntimeError("Cannot switch independent confirmation source")
            if old.get("confirmation_provenance_sha256") and old["confirmation_provenance_sha256"]!=fingerprints["confirmation_provenance_sha256"]:
                raise RuntimeError("Cannot revise registered independent provenance")
        planfile.write_text(json.dumps(fingerprints,indent=2)+"\n")
        count=0
        for stage,items in stages:
            for shard in items:
                if args.max_new_shards and count>=args.max_new_shards:
                    print(f"Paused safely after {count} new shards",flush=True)
                    return
                preflight()
                outcome=publish_shard(shard,args,source_ids[stage])
                if outcome!="verified-existing":
                    count+=1
                print(f"{shard.prefix} {outcome}; "
                      f"{shard.index+1}/{shard.count} stage shards",flush=True)
                with (folder/"progress.jsonl").open("a") as f:
                    f.write(json.dumps(dict(stage=stage,run_id=shard.run_id,
                          outcome=outcome,progress_percent=round(shard.pct,4)))+"\n")
            finish_stage(items,args,stage)
        print("All selected stages verified, analyzed and published",flush=True)


if __name__=="__main__":
    main()
