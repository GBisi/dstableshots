"""Read-only paper-gap experiments on the original QSimBench++ source.

G1: fixed-cost single-vs-distributed comparison on corrected test workloads.
G3: two-level multinomial histogram-source bootstrap.
G4: change only G checkpoint interval (50*M versus 200 total shots).

No new source dataset and no original RQ0-RQ2 result modification.
"""
from __future__ import annotations

import csv
import gzip
import json
import os
from collections import defaultdict
from itertools import combinations
from pathlib import Path

import numpy as np

from .paper_gap_core import (
    fixed_merge, paired_rq0_merge_error, pilot_medoid,
    selected_single, simulate_global_total_clock,
    source_histogram_perturbation,
)
from .rq0_core import stable_seed, tvd
from .rq0_data import NOISY_BACKENDS, references_and_counts
from .rq1_core import sample_stream, simulate_distributed

ROOT_SEED=20261026
PILOT=200
M4_SET_SIZE=70
G1_FIELDS=(
    "group_index","algorithm","qubits","split","dataset_seed","repeat",
    "budget","subset","subset_size","merger","multi_fixed_tvd",
    "single_validation_global_tvd","single_validation_family_tvd",
    "single_pilot_medoid_tvd","single_oracle_subset_tvd",
    "single_validation_global_device","single_validation_family_device",
    "single_pilot_medoid_device","single_oracle_subset_device",
    "single_pilot_estimator_shots","multi_minus_validation_global",
    "multi_minus_validation_family","multi_minus_pilot_medoid",
    "multi_minus_oracle","within_0p001_of_validation_family",
)
G3_FIELDS=(
    "group_index","algorithm","qubits","dataset_seed","subset","subset_size",
    "budget","outer","inner","uniform_tvd","consensus_tvd",
    "consensus_minus_uniform",
)
G4_FIELDS=(
    "group_index","algorithm","qubits","dataset_seed","repeat","budget",
    "subset","subset_size","merger","fixed_tvd","original_g_tvd",
    "harmonized_g_tvd","original_g_shots","harmonized_g_shots",
    "original_g_stop_reason","harmonized_g_stop_reason",
    "harmonized_minus_original_shots","harmonized_minus_original_tvd",
    "original_stop_minus_fixed","harmonized_stop_minus_fixed",
    "original_within_5pct_early","harmonized_within_5pct_early",
    "original_early","harmonized_early",
)


def corrected_split(alg,qubits):
    return ("validation" if stable_seed(ROOT_SEED,alg,qubits)%5==0
            else "test")


def subsets_for_gap(mode,alg,qubits,names=NOISY_BACKENDS):
    backends=tuple(sorted(names))
    if mode=="g1":
        return list(combinations(backends,4))+[backends]
    if mode=="g4":
        selection=[]
        for m in (2,4):
            all_choices=list(combinations(backends,m))
            ranked=sorted(all_choices,key=lambda t:
                          (stable_seed("paper-g4",20261109,alg,qubits,*t),t))
            selection.extend(sorted(ranked[:4]))
        selection.append(backends)
        return selection
    if mode=="g3":
        all4=list(combinations(backends,4))
        target=min(all4,key=lambda t:
                   (stable_seed("paper-g3-m4",20261109,alg,qubits,*t),t))
        return [target,backends]
    raise ValueError("Unknown paper gap")


def training_ranks(dataset,group_source):
    """Use ONLY RQ1 corrected validation workloads and their 100k source.

    Recorded original noiseless ideals are training labels here and never
    accessed for selecting a device on any corrected-test workload.
    """
    totals=defaultdict(lambda:[0.,0])
    family=defaultdict(lambda:[0.,0])
    trained=[]
    for group in group_source:
        alg,size=group["algorithm"],int(group["size"])
        if corrected_split(alg,size)!="validation":
            continue
        source,refs,_=references_and_counts(dataset,group,verify_circuits=True)
        trained.append((alg,size))
        for seed,noisy in sorted(source.items()):
            ideal=refs[seed]
            for q in sorted(noisy):
                d=tvd(noisy[q]/noisy[q].sum(),ideal)
                totals[q][0]+=d
                totals[q][1]+=1
                family[(alg,q)][0]+=d
                family[(alg,q)][1]+=1
    if not trained or any(totals[q][1]==0 for q in NOISY_BACKENDS):
        raise ValueError("Missing corrected validation training device samples")
    global_ranks={q:totals[q][0]/totals[q][1] for q in NOISY_BACKENDS}
    family_ranks={}
    for alg,q in family:
        t=family[(alg,q)]
        family_ranks.setdefault(alg,{})[q]=t[0]/t[1]
    return dict(global_scores=global_ranks,
                family_scores=family_ranks,
                training_workloads=[f"{a}/{n}" for a,n in trained],
                training_workload_count=len(trained),
                training_seed_examples=len(trained)*5,
                offline_validation_ideal_training=True)


def deterministic_streams(noisy,alg,size,seed,budget,repeat):
    return {
        q:sample_stream(noisy[q],budget,
                        stable_seed(ROOT_SEED,alg,size,seed,q,budget,repeat,"rq1"))
        for q in sorted(noisy)
    }


def score_g1(index,group,dataset,prior,output,*,budget=40000,repeats=3):
    alg,size=group["algorithm"],int(group["size"])
    if corrected_split(alg,size)!="test":
        return 0
    source,refs,_=references_and_counts(dataset,group,verify_circuits=True)
    groups=subsets_for_gap("g1",alg,size)
    count=0
    with gzip.open(output,"wt",newline="",encoding="utf-8",compresslevel=4) as dest:
        writer=csv.DictWriter(dest,fieldnames=G1_FIELDS)
        writer.writeheader()
        for seed,noisy in sorted(source.items()):
            ideal=refs[seed]
            for repeat in range(repeats):
                streams=deterministic_streams(noisy,alg,size,seed,budget,repeat)
                for selected in groups:
                    sub=[streams[q] for q in selected]
                    glob=min(selected,key=lambda q:(prior["global_scores"][q],q))
                    fam=min(selected,key=lambda q:(
                        prior["family_scores"].get(alg,prior["global_scores"])[q],q))
                    medoid=selected[pilot_medoid(sub,pilot=PILOT)]
                    choices={
                        "global":glob,"family":fam,"medoid":medoid,
                    }
                    single={}
                    for key,q in choices.items():
                        est=selected_single(
                            sub,selected.index(q),budget,
                            pilot_all=(key=="medoid"),pilot=PILOT,
                            outcomes=len(ideal))
                        single[key]=tvd(est["estimate"],ideal)
                        if key=="medoid":
                            medoid_estimator_shots=est["estimator_shots"]
                    oracle=min(selected,key=lambda q:(
                        tvd(selected_single(sub,selected.index(q),budget,
                                            outcomes=len(ideal))["estimate"],ideal),
                        q))
                    oracle_error=tvd(
                        selected_single(sub,selected.index(oracle),budget,
                                        outcomes=len(ideal))["estimate"],ideal)
                    for merger in ("uniform","consensus_frozen"):
                        multi=fixed_merge(sub,budget,merger,outcomes=len(ideal))
                        err=tvd(multi["estimate"],ideal)
                        assert multi["shots"]==budget
                        writer.writerow(dict(
                            group_index=index,algorithm=alg,qubits=size,split="test",
                            dataset_seed=seed,repeat=repeat,budget=budget,
                            subset="+".join(selected),subset_size=len(selected),
                            merger=merger,multi_fixed_tvd=err,
                            single_validation_global_tvd=single["global"],
                            single_validation_family_tvd=single["family"],
                            single_pilot_medoid_tvd=single["medoid"],
                            single_oracle_subset_tvd=oracle_error,
                            single_validation_global_device=glob,
                            single_validation_family_device=fam,
                            single_pilot_medoid_device=medoid,
                            single_oracle_subset_device=oracle,
                            single_pilot_estimator_shots=medoid_estimator_shots,
                            multi_minus_validation_global=err-single["global"],
                            multi_minus_validation_family=err-single["family"],
                            multi_minus_pilot_medoid=err-single["medoid"],
                            multi_minus_oracle=err-oracle_error,
                            within_0p001_of_validation_family=int(
                                err<=single["family"]+.001)))
                        count+=1
    return count


def score_g4(index,group,dataset,output,*,budget=40000,repeats=3,
             epsilon=.005):
    alg,size=group["algorithm"],int(group["size"])
    source,refs,_=references_and_counts(dataset,group,verify_circuits=True)
    groups=subsets_for_gap("g4",alg,size)
    count=0
    with gzip.open(output,"wt",newline="",encoding="utf-8",compresslevel=4) as dest:
        writer=csv.DictWriter(dest,fieldnames=G4_FIELDS)
        writer.writeheader()
        for seed,noisy in sorted(source.items()):
            ideal=refs[seed]
            for repeat in range(repeats):
                streams=deterministic_streams(noisy,alg,size,seed,budget,repeat)
                for selected in groups:
                    sub=[streams[q] for q in selected]
                    for merger in ("uniform","consensus_frozen"):
                        orig=simulate_distributed(
                            sub,budget,epsilon,"G",merger,outcomes=len(ideal))
                        now=simulate_global_total_clock(
                            sub,budget,epsilon,merger,outcomes=len(ideal),
                            check_interval=200)
                        fixed=fixed_merge(sub,budget,merger,outcomes=len(ideal))
                        d_orig=tvd(orig["estimate"],ideal)
                        d_now=tvd(now["estimate"],ideal)
                        d_fixed=tvd(fixed["estimate"],ideal)
                        if len(sub)==4:
                            if (orig["shots"]!=now["shots"] or
                                abs(d_orig-d_now)>1e-12 or
                                not np.array_equal(orig["per_device_shots"],
                                                   now["per_device_shots"])):
                                raise AssertionError("M=4 clock equivalence violated")
                        writer.writerow(dict(
                            group_index=index,algorithm=alg,qubits=size,
                            dataset_seed=seed,repeat=repeat,budget=budget,
                            subset="+".join(selected),subset_size=len(selected),
                            merger=merger,fixed_tvd=d_fixed,
                            original_g_tvd=d_orig,harmonized_g_tvd=d_now,
                            original_g_shots=orig["shots"],
                            harmonized_g_shots=now["shots"],
                            original_g_stop_reason=orig["stop_reason"],
                            harmonized_g_stop_reason=now["stop_reason"],
                            harmonized_minus_original_shots=now["shots"]-orig["shots"],
                            harmonized_minus_original_tvd=d_now-d_orig,
                            original_stop_minus_fixed=d_orig-d_fixed,
                            harmonized_stop_minus_fixed=d_now-d_fixed,
                            original_within_5pct_early=(
                                int(d_orig-d_fixed<=.05*d_fixed+1e-12)
                                if orig["shots"]<budget else ""),
                            harmonized_within_5pct_early=(
                                int(d_now-d_fixed<=.05*d_fixed+1e-12)
                                if now["shots"]<budget else ""),
                            original_early=int(orig["shots"]<budget),
                            harmonized_early=int(now["shots"]<budget)))
                        count+=1
    return count


def score_g3(index,group,dataset,output,*,budget=40000,
             outer=32,inner=3):
    alg,size=group["algorithm"],int(group["size"])
    if size not in (4,14):
        return 0
    source,refs,_=references_and_counts(dataset,group,verify_circuits=True)
    subset_choices=subsets_for_gap("g3",alg,size)
    count=0
    with gzip.open(output,"wt",newline="",encoding="utf-8",compresslevel=4) as dest:
        writer=csv.DictWriter(dest,fieldnames=G3_FIELDS)
        writer.writeheader()
        for seed,noisy in sorted(source.items()):
            ideal=refs[seed]
            for o in range(outer):
                boot_source={}
                for q in sorted(noisy):
                    rng=np.random.default_rng(stable_seed(
                        "paper-g3",20261109,alg,size,seed,o,q))
                    boot_source[q]=source_histogram_perturbation(noisy[q],rng)
                for r in range(inner):
                    simulated={}
                    for q in sorted(noisy):
                        rng=np.random.default_rng(stable_seed(
                            "paper-g3-inner",20261109,alg,size,seed,o,r,q))
                        simulated[q]=rng.multinomial(
                            budget,boot_source[q]/boot_source[q].sum())
                    for subset in subset_choices:
                        m=len(subset)
                        shots=np.array([budget//m+int(j<budget%m)
                                        for j in range(m)])
                        # Reuse the first n_j draws from each simulated stream
                        # in a fixed-size allocation; simulate multinomial
                        # with exactly n_j at the same perturbed source probs.
                        counts=np.stack([
                            np.random.default_rng(stable_seed(
                                "paper-g3-alloc",20261109,alg,size,seed,o,
                                r,q,m)).multinomial(
                                    int(n),boot_source[q]/boot_source[q].sum())
                            for q,n in zip(subset,shots)])
                        if int(counts.sum())!=budget:
                            raise AssertionError("Source bootstrap shot ledger")
                        effects=paired_rq0_merge_error(counts,ideal)
                        writer.writerow(dict(
                            group_index=index,algorithm=alg,qubits=size,
                            dataset_seed=seed,subset="+".join(subset),
                            subset_size=m,budget=budget,outer=o,inner=r,
                            **effects))
                        count+=1
    return count
