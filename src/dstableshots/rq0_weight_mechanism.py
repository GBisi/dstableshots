"""Read-only mechanism diagnostics for all archived RQ0-v2 consensus weights.

The 100000-shot singleton ideal TVD on each circuit/seed is an OFFLINE source
quality reference. It never influences the deployed original merge policy.
"""
from __future__ import annotations
import csv
import gzip
import math
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import numpy as np
from dstableshots.rq0_data import NOISY_BACKENDS

BUDGETS=(10000,20000,40000,60000,80000,100000)
POLICIES={"uniform","pool","consensus","robust_consensus"}
EXPECTED_ROWS=178560
EXPECTED_SCENARIOS=44460


@dataclass(frozen=True)
class Scenario:
    split:str
    algorithm:str
    qubits:int
    seed:int
    subset:str
    allocation:str
    budget:int
    repeat:int
    weights:tuple[float,...]
    source_errors:tuple[float,...]
    uniform_tvd:float
    consensus_tvd:float
    robust_tvd:float

    @property
    def names(self):
        return tuple(self.subset.split("+"))


def read_scenarios(path:Path, *, expected_full=True):
    """Yield each scenario once, after validating four paired method rows."""
    source={}
    single_full_rows=0
    with gzip.open(path,"rt",newline="",encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["policy"]!="single" or row["budget"]!="100000":
                continue
            single_full_rows+=1
            if row["repeat"]!="0":
                continue
            key=(row["algorithm"],int(row["qubits"]),int(row["dataset_seed"]),
                 row["subset"])
            if key in source:
                raise ValueError("Duplicate 100k singleton quality reference")
            source[key]=float(row["ideal_tvd"])
    if expected_full and (len(source)!=40 or single_full_rows!=120):
        raise ValueError(f"Missing source controls: {len(source)} / {single_full_rows}")

    def consume(key,methods):
        if key is None:
            return None
        if set(methods)!=POLICIES:
            raise ValueError(f"Missing policies for {key}: {sorted(methods)}")
        split,alg,q,seed,subset,allocation,budget,repeat=key
        names=tuple(subset.split("+"))
        m=len(names)
        weights=tuple(float(x) for x in methods["consensus"]["weights"].split(";"))
        uniform=tuple(float(x) for x in methods["uniform"]["weights"].split(";"))
        robust=tuple(float(x) for x in methods["robust_consensus"]["weights"].split(";"))
        if not 2<=m<=8 or names!=tuple(sorted(names)):
            raise ValueError("Invalid unsorted or out-of-range subset")
        if len(weights)!=m or len(uniform)!=m or len(robust)!=m:
            raise ValueError("Weight vector length does not match subset")
        if (any(not math.isfinite(w) or w<0 or w>1 for w in weights)
                or abs(sum(weights)-1)>1e-6):
            raise ValueError("Invalid normalized consensus weights")
        if any(abs(x-1/m)>2e-7 for x in uniform):
            raise ValueError("Uniform weights fail identity")
        if any(abs(z-(.5/m+.5*w))>3e-7
               for z,w in zip(robust,weights)):
            raise ValueError("Robust weights fail convex-shrinkage identity")
        if m==2 and any(abs(x-.5)>2e-7 for x in weights):
            raise ValueError("Two-QPU symmetry identity failed")
        try:
            errors=tuple(source[(alg,q,seed,name)] for name in names)
        except KeyError as exc:
            raise ValueError(f"Missing 100k source reference: {exc}") from exc
        return Scenario(
            split,alg,q,seed,subset,allocation,budget,repeat,weights,errors,
            float(methods["uniform"]["ideal_tvd"]),
            float(methods["consensus"]["ideal_tvd"]),
            float(methods["robust_consensus"]["ideal_tvd"]),
        )

    pending_key=None
    pending={}
    raw_rows=multi_rows=scenarios=0
    seen_scenarios=set()
    seen_subsets=set()
    seen_groups=set()
    seen_seeds=set()
    seen_budgets=set()
    seen_allocations=set()

    def checked_consume(key,methods):
        if key in seen_scenarios:
            raise ValueError(f"Repeated scenario key: {key}")
        seen_scenarios.add(key)
        seen_groups.add((key[1],key[2]))
        seen_seeds.add(key[3])
        seen_subsets.add(key[4])
        seen_allocations.add(key[5])
        seen_budgets.add(key[6])
        return consume(key,methods)

    with gzip.open(path,"rt",newline="",encoding="utf-8") as f:
        for row in csv.DictReader(f):
            raw_rows+=1
            policy=row["policy"]
            if policy=="single":
                continue
            if policy not in POLICIES:
                raise ValueError("Unexpected method in RQ0 archive")
            multi_rows+=1
            key=(row["split"],row["algorithm"],int(row["qubits"]),
                 int(row["dataset_seed"]),row["subset"],row["allocation"],
                 int(row["budget"]),int(row["repeat"]))
            if pending_key is not None and key!=pending_key:
                scenarios+=1
                yield checked_consume(pending_key,pending)
                pending={}
            pending_key=key
            if policy in pending:
                raise ValueError("Duplicate method within scenario")
            pending[policy]=row
        if pending_key is not None:
            scenarios+=1
            yield checked_consume(pending_key,pending)
    if expected_full:
        subset_counts={m:sum(1 for names in seen_subsets
                             if len(names.split("+"))==m)
                       for m in range(2,9)}
        expected_subsets=dict(zip(range(2,9),(28,56,70,56,28,8,1)))
        if (raw_rows!=EXPECTED_ROWS or
                multi_rows!=EXPECTED_SCENARIOS*4 or
                scenarios!=EXPECTED_SCENARIOS or
                len(seen_scenarios)!=EXPECTED_SCENARIOS or
                subset_counts!=expected_subsets or
                seen_seeds!=set(range(5)) or
                seen_allocations!={"equal","unequal"} or
                seen_budgets!=set(BUDGETS) or len(seen_groups)!=1):
            raise ValueError(
                f"Full-scope audit failure: rows={raw_rows}, multi={multi_rows}, "
                f"scenarios={scenarios}, subsets_by_size={subset_counts}, "
                f"groups={seen_groups}, seeds={seen_seeds}, "
                f"budgets={seen_budgets}, allocations={seen_allocations}"
            )


def compute_mechanism(s:Scenario):
    """Offline alignment between learned weights and full-shot source errors."""
    w=s.weights
    e=s.source_errors
    m=len(w)
    if m!=len(e):
        raise ValueError("Mismatched backend quality and weights")
    unweighted=sum(e)/m
    weighted=sum(x*y for x,y in zip(w,e))
    better=equal=0
    for i,j in combinations(range(m),2):
        dw=w[i]-w[j]
        de=e[i]-e[j]
        if abs(dw)>1e-9 and abs(de)>1e-10:
            equal+=1
            better+=int(dw*de<0)
    w_rank=sorted(range(m),key=lambda i:w[i],reverse=True)
    e_rank=sorted(range(m),key=lambda i:e[i])
    eligible=(m>2 and w[w_rank[0]]-w[w_rank[1]]>1e-9
              and e[e_rank[1]]-e[e_rank[0]]>1e-10)
    gain=s.uniform_tvd-s.consensus_tvd
    preference=unweighted-weighted
    neff=1/sum(v*v for v in w)
    return {
        "gain":gain,"harmful":int(gain < -1e-10),
        "beneficial":int(gain>1e-10),
        "uniform_tvd":s.uniform_tvd,"consensus_tvd":s.consensus_tvd,
        "robust_tvd":s.robust_tvd,
        "offline_quality_preference":preference,
        "alignment_positive":int(preference>1e-10),
        "effective_qpus":neff,"effective_ratio":neff/m,
        "pair_correct":better,"pair_compared":equal,
        "top_eligible":int(eligible),
        "top_correct":int(eligible and w_rank[0]==e_rank[0]),
    }


class Outcome:
    FIELD=("gain","harmful","beneficial","uniform_tvd","consensus_tvd",
           "robust_tvd","offline_quality_preference","alignment_positive",
           "effective_qpus","effective_ratio","pair_correct",
           "pair_compared","top_eligible","top_correct")
    __slots__=("n","sums")
    def __init__(self):
        self.n=0
        self.sums=[0.]*len(self.FIELD)

    def add(self,v):
        self.n+=1
        for i,k in enumerate(self.FIELD):
            self.sums[i]+=float(v[k])

    def export(self):
        d=dict(zip(self.FIELD,self.sums))
        n=self.n
        return {
            "n":n,
            "mean_consensus_gain_tvd":d["gain"]/n,
            "fraction_harmed":d["harmful"]/n,
            "fraction_helped":d["beneficial"]/n,
            "mean_uniform_ideal_tvd":d["uniform_tvd"]/n,
            "mean_consensus_ideal_tvd":d["consensus_tvd"]/n,
            "mean_robust_ideal_tvd":d["robust_tvd"]/n,
            "mean_offline_quality_preference":d["offline_quality_preference"]/n,
            "fraction_alignment_positive":d["alignment_positive"]/n,
            "mean_effective_qpus":d["effective_qpus"]/n,
            "mean_effective_ratio":d["effective_ratio"]/n,
            "valid_backend_pairs":int(d["pair_compared"]),
            "pair_weight_quality_concordance":(
                d["pair_correct"]/d["pair_compared"]
                if d["pair_compared"] else ""),
            "eligible_top_weight_scenarios":int(d["top_eligible"]),
            "top_weight_selects_lowest_error_fraction":(
                d["top_correct"]/d["top_eligible"]
                if d["top_eligible"] else ""),
        }


class Backend:
    __slots__=("n","total_weight","relative","below","total_error","worst","best")
    def __init__(self):
        self.n=0
        self.total_weight=0.
        self.relative=0.
        self.below=0
        self.total_error=0.
        self.worst=0
        self.best=0

    def add(self,w,error,m,all_errors):
        self.n+=1
        self.total_weight+=w
        self.relative+=w-1/m
        self.below+=int(w<1/m-1e-9)
        self.total_error+=error
        self.worst+=int(error>=max(all_errors)-1e-10)
        self.best+=int(error<=min(all_errors)+1e-10)

    def export(self):
        return {
            "n":self.n,
            "mean_consensus_weight":self.total_weight/self.n,
            "mean_excess_weight_vs_uniform":self.relative/self.n,
            "fraction_downweighted":self.below/self.n,
            "mean_offline_100k_ideal_tvd":self.total_error/self.n,
            "fraction_worst_source_backend":self.worst/self.n,
            "fraction_best_source_backend":self.best/self.n,
        }


class MechanismSummary:
    def __init__(self):
        self.n=0
        self.overall=defaultdict(Outcome)
        self.alg=defaultdict(Outcome)
        self.workload=defaultdict(Outcome)
        self.subset=defaultdict(Outcome)
        self.workload_subset=defaultdict(Outcome)
        self.kyoto=defaultdict(Outcome)
        self.kyoto_workload=defaultdict(Outcome)
        self.by_alignment=defaultdict(Outcome)
        self.backends=defaultdict(Backend)
        self.backend_alg=defaultdict(Backend)

    def consume(self,s):
        self.n+=1
        m=len(s.weights)
        measures=compute_mechanism(s)
        k=(s.split,s.allocation,s.budget,m)
        self.overall[k].add(measures)
        self.alg[(*k,s.algorithm)].add(measures)
        self.workload[(*k,s.algorithm,s.qubits)].add(measures)
        self.subset[(*k,s.subset)].add(measures)
        self.workload_subset[(*k,s.algorithm,s.qubits,s.subset)].add(measures)
        membership="present" if "FakeKyoto" in s.names else "absent"
        self.kyoto[(*k,membership)].add(measures)
        self.kyoto_workload[(*k,s.algorithm,s.qubits,membership)].add(measures)
        self.by_alignment[(*k,"aligned" if measures["offline_quality_preference"]>1e-10
                           else "not_aligned")].add(measures)
        for i,name in enumerate(s.names):
            self.backends[(*k,name)].add(s.weights[i],s.source_errors[i],m,
                                         s.source_errors)
            self.backend_alg[(*k,s.algorithm,name)].add(
                s.weights[i],s.source_errors[i],m,s.source_errors)

    def tables(self,dest):
        b=("split","allocation","budget","subset_size")
        write_table(dest/"mechanism_overall.csv",b,self.overall)
        write_table(dest/"mechanism_by_algorithm.csv",(*b,"algorithm"),self.alg)
        write_table(dest/"mechanism_by_workload.csv",(*b,"algorithm","qubits"),
                    self.workload)
        write_table(dest/"mechanism_by_exact_subset.csv",(*b,"subset"),
                    self.subset)
        write_table(dest/"mechanism_by_workload_subset.csv.gz",
                    (*b,"algorithm","qubits","subset"),self.workload_subset,
                    compress=True)
        write_table(dest/"mechanism_by_kyoto_presence.csv",(*b,"kyoto"),
                    self.kyoto)
        write_table(dest/"mechanism_kyoto_by_workload.csv",
                    (*b,"algorithm","qubits","kyoto"),self.kyoto_workload)
        write_table(dest/"mechanism_by_quality_alignment.csv",
                    (*b,"offline_quality_alignment"),self.by_alignment)
        write_table(dest/"consensus_weights_by_backend.csv",(*b,"backend"),
                    self.backends)
        write_table(dest/"consensus_weights_by_backend_algorithm.csv",
                    (*b,"algorithm","backend"),self.backend_alg)


def write_table(path:Path,columns,values,*,compress=False):
    if not values:
        raise ValueError(f"Empty table: {path}")
    row_fields=list(next(iter(values.values())).export())
    opener=gzip.open if compress else open
    with opener(path,"wt",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=[*columns,*row_fields])
        w.writeheader()
        for key,value in sorted(values.items()):
            w.writerow(dict(zip(columns,key))|value.export())



def cluster_bootstrap(stats, *, metric, bootstraps=1600, seed=20261109):
    """Resample algorithm-size workload clusters, not individual subsets.

    Uses the exact observed scenario count per cluster to reconstruct
    the pooled scenario-level descriptive mean. These intervals are
    exploratory, unadjusted and conditional on the archived source.
    """
    entries=list(stats)
    if len(entries)<2:
        return None
    if metric not in Outcome.FIELD:
        raise KeyError(metric)
    idx=Outcome.FIELD.index(metric)
    sums=np.asarray([o.sums[idx] for o in entries],dtype=float)
    counts=np.asarray([o.n for o in entries],dtype=float)
    rng=np.random.default_rng(seed)
    draws=rng.integers(0,len(entries),size=(bootstraps,len(entries)))
    means=sums[draws].sum(axis=1)/counts[draws].sum(axis=1)
    return {
        "n_clusters":len(entries),
        "mean":float(sums.sum()/counts.sum()),
        "ci95_low":float(np.quantile(means,.025)),
        "ci95_high":float(np.quantile(means,.975)),
    }

def render_report(dest:Path,s:MechanismSummary):
    def q(table,m=8,b=40000,extra=(),allocation="equal",split="test"):
        key=(split,allocation,b,m,*extra)
        return table[key].export()
    lines=[
        "# RQ0 v2 — Consensus-weight mechanism over all 247 subsets",
        "",
        "**Completed source-histogram diagnostic only.** Original final-shot "
        "weights are taken from all 88 audited raw shards; no QPUs are "
        "re-executed. Full 100k-shot single-QPU records on each original "
        "circuit and seed give offline backend-to-ideal errors, which were "
        "**not available to the deployable RQ0 merger**.",
        "",
        f"Coverage: **{s.n:,} paired distributed scenarios** from all 247 "
        "multi-QPU subsets, six total-shot budgets, two allocations and "
        "all algorithm-size groups and seeds.",
        "",
        "## Learned weights and agreement with ideal source quality",
        "",
        "Positive gain = TVD(uniform,ideal) minus TVD(consensus,ideal). "
        "Offline quality preference = mean source 100k-shot single-QPU "
        "TVD minus consensus-weighted mean source TVD (positive means "
        "the learned weights favor more faithful devices). Pair concordance "
        "tests whether the higher-weight device has lower offline source TVD.",
        "",
        "| QPUs | Mean consensus gain | Harmed | Effective QPUs | "
        "Offline quality preference | Pair concordance |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for m in range(2,9):
        d=q(s.overall,m=m)
        conc=d["pair_weight_quality_concordance"]
        lines.append(
            f"| {m} | {d['mean_consensus_gain_tvd']:+.6f} | "
            f"{d['fraction_harmed']:.1%} | {d['mean_effective_qpus']:.2f} | "
            f"{d['mean_offline_quality_preference']:+.6f} | "
            + (f"{conc:.1%} |" if conc!="" else "N/A, uniform weights |")
        )
    lines.extend([
        "",
        "Effective count = 1/sum(weights squared), not the number of "
        "executing QPUs. M=2 symmetric leave-one-out consensus has "
        "identical weights; ranking is statistically unidentifiable.",
        "",
        "## FakeKyoto subset membership (M=4, B=40k)",
        "",
        "| Kyoto | Scenarios | Mean gain | Fraction harmed | Offline preference |",
        "|---|---:|---:|---:|---:|",
    ])
    for status in ("present","absent"):
        d=q(s.kyoto,m=4,extra=(status,))
        lines.append(
            f"| {status} | {d['n']:,} | "
            f"{d['mean_consensus_gain_tvd']:+.6f} | "
            f"{d['fraction_harmed']:.1%} | "
            f"{d['mean_offline_quality_preference']:+.6f} |"
        )
    lines.extend([
        "",
        "## All-eight backend weights (B=40k)",
        "",
        "| Backend | Mean consensus weight | Fraction below 1/8 | "
        "Mean single-backend 100k ideal TVD | Fraction worst in subset |",
        "|---|---:|---:|---:|---:|",
    ])
    for name in NOISY_BACKENDS:
        d=q(s.backends,extra=(name,))
        lines.append(
            f"| {name} | {d['mean_consensus_weight']:.4f} | "
            f"{d['fraction_downweighted']:.1%} | "
            f"{d['mean_offline_100k_ideal_tvd']:.5f} | "
            f"{d['fraction_worst_source_backend']:.1%} |"
        )
    lines.extend([
        "",
        "## Circuit-family failures (M=8, B=40k)",
        "",
        "| Family | Consensus gain | Harmed | Source-quality preference | "
        "Pair concordance |",
        "|---|---:|---:|---:|---:|",
    ])
    for alg in sorted({k[-1] for k in s.alg}):
        d=q(s.alg,extra=(alg,))
        lines.append(
            f"| {alg} | {d['mean_consensus_gain_tvd']:+.6f} | "
            f"{d['fraction_harmed']:.1%} | "
            f"{d['mean_offline_quality_preference']:+.6f} | "
            f"{d['pair_weight_quality_concordance']:.1%} |"
        )
    lines.extend([
        "",
        "## Shot-budget sensitivity (all eight QPUs)",
        "",
        "| Total shots | Consensus gain | Effective QPUs | "
        "Offline preference | Harmed |",
        "|---:|---:|---:|---:|---:|",
    ])
    for b in BUDGETS:
        d=q(s.overall,b=b)
        lines.append(
            f"| {b:,} | {d['mean_consensus_gain_tvd']:+.6f} | "
            f"{d['mean_effective_qpus']:.2f} | "
            f"{d['mean_offline_quality_preference']:+.6f} | "
            f"{d['fraction_harmed']:.1%} |"
        )
    lines.extend([
        "",
        "## Exploratory workload-cluster uncertainty",
        "",
        "These 95% bootstrap intervals resample the **algorithm-size workload "
        "groups**, not overlapping subset/repeat records. They use "
        "1600 draws, seed 20261109, and are unadjusted, source-conditional "
        "and exploratory.",
        "",
        "| QPUs | Metric | Estimate | 95% cluster-bootstrap CI | Clusters |",
        "|---:|---|---:|---|---:|",
    ])
    for m in (4,8):
        group=[v for k,v in s.workload.items()
               if k[0]=="test" and k[1]=="equal" and
                  k[2]==40000 and k[3]==m]
        for metric,label in (
                ("gain","Consensus improvement in ideal TVD"),
                ("offline_quality_preference",
                 "Offline weight–quality preference")):
            ci=cluster_bootstrap(group,metric=metric)
            if ci is None:
                raise ValueError("Expected multiple workload clusters")
            lines.append(
                f"| {m} | {label} | {ci['mean']:+.6f} | "
                f"[{ci['ci95_low']:+.6f}, {ci['ci95_high']:+.6f}] | "
                f"{ci['n_clusters']} |"
            )
    lines.extend([
        "",
        "## Conditional alignment versus actual consensus outcomes",
        "",
        "This table uses ideal-labeled source quality only to stratify "
        "the retrospective results: it is **not** a deployable "
        "quality estimator or selection rule.",
        "",
        "| QPUs | Offline alignment | N | Mean consensus gain | Fraction harmed |",
        "|---:|---|---:|---:|---:|",
    ])
    for m in (4,8):
        for state in ("aligned","not_aligned"):
            key=("test","equal",40000,m,state)
            # A category can legitimately have zero observations; avoid
            # turning a scientifically meaningful zero into a report crash.
            if key not in s.by_alignment:
                lines.append(f"| {m} | {state} | 0 | N/A | N/A |")
                continue
            d=s.by_alignment[key].export()
            lines.append(
                f"| {m} | {state} | {d['n']:,} | "
                f"{d['mean_consensus_gain_tvd']:+.6f} | "
                f"{d['fraction_harmed']:.1%} |"
            )
    lines.extend([
        "",
        "## Interpretation and limits",
        "",
        "- An archived backend's 100k single-device ideal TVD equals its "
        "original stored noisy histogram error to the exact ideal for "
        "the same circuit and seed. This supplies a finite-sample "
        "offline *evaluation reference*, not a calibration device.",
        "- Strong positive alignment or Kyoto attenuation would support "
        "a backend-quality mechanism, but neither proves that a "
        "deployable subset selection policy can recognize those "
        "backends on fresh circuits.",
        "- Wrong consensus weighting may arise from shared biased "
        "majorities, finite-shot empirical disagreement, or both; "
        "correlation in these diagnostics is not a causal mechanism.",
        "- All 247 subsets share the same eight QPUs, source seeds and "
        "workloads. Scenario-level percentages are descriptive, not "
        "millions of independent validations. Use workload-clustered "
        "inference for new scientific claims.",
        "- RQ0's weights come from full target-circuit measurements; "
        "RQ1/RQ2 freeze weights after 200 target-circuit shots. "
        "Treat these as distinct deployed estimators.",
        "- Concern C (finite-source noisy histogram uncertainty) is "
        "unchanged, as requested. No temporal drift or physical-QPU "
        "performance can be inferred.",
        "",
        "## Machine-readable exhaustive results",
        "",
        "Overall, by_algorithm, by_workload, by_exact_subset, "
        "by_workload_subset (compressed), Kyoto-present/absent, "
        "and backend-weight-by-family tables are published alongside "
        "this report, with matching source-archive hashes in the manifest.",
        "",
        "**Independent confirmation:** the frozen DSS-HA versus VAR-HA "
        "primary test remains unchanged and requires independently "
        "generated source circuits or noise conditions.",
    ])
    (dest/"REPORT.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
