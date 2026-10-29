"""Streaming structural audit of a completed RQ2 shard.

Run immediately before raw publication. This is a correctness and coverage
audit, NOT a statistical validation of ideal-fidelity claims.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import math
from itertools import combinations, product
from pathlib import Path

from .rq0_data import NOISY_BACKENDS
from .rq2_core import POLICIES, MERGERS

KEY=("dataset_seed","subset","budget","repeat","merger","policy")
FIELDS=("arm","split","algorithm","qubits","dataset_seed","subset",
        "subset_qpus","budget","repeat","merger","policy","epsilon",
        "patience","shots","ideal_tvd","stop_reason","per_device_shots",
        "merge_weights","check_total_shots","trace_sha256")


def _finite(v):
    x=float(v)
    if not math.isfinite(x):
        raise ValueError("Nonfinite numeric field")
    return x


def _subsets(m):
    return [tuple(c) for k in range(1,m+1)
            for c in combinations(range(m),k)]


def audit_run(folder: Path) -> dict:
    """Check all rows, full shard coverage, cost ledgers and checkpoints.

    The audit uses <1 trial of resident CSV rows. Observed trial keys are
    retained as a set to identify duplicates and missing factorial cells.
    """
    folder=Path(folder)
    meta=json.loads((folder/"manifest.json").read_text())
    if meta.get("status")!="complete":
        raise ValueError("Refusing incomplete RQ2 manifest")
    for name in ("budgets","patience","epsilons","policies","mergers"):
        if not meta.get(name):
            raise ValueError(f"Missing manifest design field {name}")
    if not set(meta["policies"])<=set(POLICIES) or not set(meta["mergers"])<=set(MERGERS):
        raise ValueError("Unrecognized source design")
    m=int(meta["source_qpus"])
    ranges=_subsets(m)
    start=int(meta["subset_start"])
    end=int(meta["subset_end_exclusive"])
    if not (1<=m<=8 and 0<=start<end<=len(ranges) and
            end-start==meta["selected_subsets"]):
        raise ValueError("Manifest subset coverage mismatch")
    selected=ranges[start:end]
    sizes=[len(x) for x in selected]
    # For genuine QSimBench++ groups, verify actual names and subset order.
    names=tuple(sorted(NOISY_BACKENDS))
    known_subsets=None
    if m==8 and meta.get("source_commit"):
        known_subsets={
            "+".join(names[j] for j in tuple_):len(tuple_)
            for tuple_ in selected
        }
    config={(float(e),int(p)) for e in meta["epsilons"]
            for p in meta["patience"]}
    if len(config)!=len(meta["epsilons"])*len(meta["patience"]):
        raise ValueError("Repeated detector settings")

    observed=set()
    found_subsets={}
    rows=0
    n_trials=0
    source_seeds=set()
    current_key=None
    current_B=set()
    current_A=0
    current_weight=None
    current_cap=0
    current_n=0
    current_trace=None

    def finish_trial():
        nonlocal n_trials
        if current_key is None:
            return
        if current_A!=1 or current_B!=config:
            raise ValueError(f"Missing or duplicate A/B detector arms: {current_key}")
        n_trials+=1

    with gzip.open(folder/"observations.csv.gz","rt",newline="") as f:
        reader=csv.DictReader(f)
        if tuple(reader.fieldnames or ())!=FIELDS:
            raise ValueError("Unexpected RQ2 CSV schema")
        for row in reader:
            rows+=1
            key=tuple(row[k] for k in KEY)
            if key!=current_key:
                finish_trial()
                if key in observed:
                    raise ValueError("Nonconsecutive duplicate trial")
                observed.add(key)
                current_key=key
                current_A=0
                current_B=set()
                current_weight=None
                current_cap=int(row["budget"])
                current_n=int(row["subset_qpus"])
                current_trace=None
            subset=row["subset"]
            members=subset.split("+")
            size=len(members)
            if size!=current_n or len(set(members))!=size:
                raise ValueError("Invalid backend subset")
            found_subsets[subset]=size
            if (known_subsets is not None and
                known_subsets.get(subset)!=size):
                raise ValueError("Backend subset not in selected exhaustive slice")
            if (row["algorithm"]!=meta["algorithm"] or
                int(row["qubits"])!=int(meta["qubits"])):
                raise ValueError("Algorithm-size mismatch")
            seed=int(row["dataset_seed"])
            source_seeds.add(seed)
            if row["budget"] not in {str(x) for x in meta["budgets"]}:
                raise ValueError("Unknown ceiling")
            if not 0<=int(row["repeat"])<int(meta["repeats"]):
                raise ValueError("Unknown repeat")
            if row["merger"] not in meta["mergers"]:
                raise ValueError("Unknown merger")
            expected_policy={"single"} if size==1 else set(meta["policies"])
            if row["policy"] not in expected_policy:
                raise ValueError("Unknown policy")
            cap=int(row["budget"])
            alloc=json.loads(row["per_device_shots"])
            weights=json.loads(row["merge_weights"])
            if len(alloc)!=size or len(weights)!=size:
                raise ValueError("Device ledger/weight count mismatch")
            if any(not isinstance(x,int) or x<200 or x>cap for x in alloc):
                raise ValueError("Nonpositive pilot ledger or excess allocation")
            if any(not 0<=_finite(x)<=1 for x in weights):
                raise ValueError("Invalid frozen merge weights")
            if not math.isclose(sum(weights),1.,abs_tol=1e-9):
                raise ValueError("Nonunit frozen merge weights")
            if row["merger"]=="uniform" or size==2:
                if any(abs(w-1./size)>1e-9 for w in weights):
                    raise ValueError("Uniform/two-QPU weights must be uniform")
            if current_weight is None:
                current_weight=weights
            elif any(abs(a-b)>1e-9 for a,b in zip(current_weight,weights)):
                raise ValueError("Merge weights changed within a trial")
            shot=int(row["shots"])
            if not (sum(alloc)==shot and size*200<=shot<=cap):
                raise ValueError("Executed-shot ledger invalid")
            if not 0<=_finite(row["ideal_tvd"])<=1.:
                raise ValueError("Ideal TVD outside [0,1]")
            sha=row["trace_sha256"]
            if len(sha)!=64 or any(c not in "0123456789abcdef" for c in sha):
                raise ValueError("Invalid trace SHA-256")
            if row["arm"]=="A_fixed":
                if current_A or row["epsilon"] or row["patience"] or current_B:
                    raise ValueError("Duplicate/misordered A arm")
                if shot!=cap or row["stop_reason"]!="cap" or row["check_total_shots"]:
                    raise ValueError("A arm must execute exactly B shots")
                final_min=max(200,int(math.floor(.1*cap/size/50))*50)
                if min(alloc)<final_min:
                    raise ValueError("Final-horizon sample floor violated")
                current_A=1
                current_trace=sha
            elif row["arm"]=="B_global":
                if current_A!=1:
                    raise ValueError("B arm encountered before A arm")
                cfg=(_finite(row["epsilon"]),int(row["patience"]))
                if cfg not in config or cfg in current_B:
                    raise ValueError("Unexpected/duplicate global detector")
                current_B.add(cfg)
                if row["stop_reason"]=="global_stable":
                    if (shot-int(row["check_total_shots"])!=0 or
                        (shot-size*200)%200!=0):
                        raise ValueError("Global stop not at common total-shot checkpoint")
                elif row["stop_reason"]=="cap":
                    if shot!=cap or row["check_total_shots"]:
                        raise ValueError("Incorrect B cap outcome")
                    if sha!=current_trace:
                        raise ValueError("B cap must share A's full allocation trace")
                else:
                    raise ValueError("Unknown global-stop reason")
            else:
                raise ValueError("Unknown experiment arm")
    finish_trial()
    if rows!=int(meta["observations"]):
        raise ValueError(f"CSV observations {rows} != manifest {meta['observations']}")
    if not len(source_seeds)==int(meta["source_seeds_evaluated"]):
        raise ValueError("Source seed coverage mismatch")
    if meta.get("source_commit") and source_seeds!=set(range(5)):
        raise ValueError("Archived source run must contain all five source seeds")
    if len(found_subsets)!=len(sizes) or sorted(found_subsets.values())!=sorted(sizes):
        raise ValueError("Subset coverage mismatch")
    # Check every expected seed/subset/budget/repeat/merge/policy key, not
    # merely total row count. This detects a missing cell with duplicate rows.
    subset_names=sorted(found_subsets,key=lambda s:(
        len(s.split("+")),tuple(s.split("+"))))
    expected=set()
    for seed,subset,budget,repeat,merger in product(
            sorted(source_seeds),subset_names,meta["budgets"],
            range(meta["repeats"]),meta["mergers"]):
        policies=("single",) if len(subset.split("+"))==1 else meta["policies"]
        for policy in policies:
            expected.add((str(seed),subset,str(budget),str(repeat),merger,policy))
    if observed!=expected or n_trials!=len(expected):
        raise ValueError("Missing or duplicate factorial trial keys")
    return dict(status="verified",run_id=meta["run_id"],
                shard_range=[start,end],source_seeds=len(source_seeds),
                unique_subsets=len(found_subsets),trials=n_trials,
                observations=rows,detector_settings=len(config),
                sha256_observations=hashlib.sha256(
                    (folder/"observations.csv.gz").read_bytes()).hexdigest())
