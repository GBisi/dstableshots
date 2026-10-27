"""Streaming RQ1 exhaustive-subset analysis with fixed-shot paired degradation.

Uses original matched replay observations, no online access to ideal information.
Nested comparisons hold circuit, seed, budget, replay, and method fixed; adding a
QPU necessarily changes the per-QPU shot reservations and possibly merger weights.
"""
from __future__ import annotations

import csv
import gzip
import json
from array import array
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path

import numpy as np

from .rq0_data import NOISY_BACKENDS

KEYS = ("split", "merger", "budget", "epsilon", "subset_size", "method")
BY_SUBSET_KEYS = ("split", "algorithm", "merger", "budget", "epsilon", "subset", "subset_size", "method")
BY_FAMILY_KEYS = ("split", "algorithm", "merger", "budget", "epsilon", "subset_size", "method")
BY_WORKLOAD_KEYS = ("split", "algorithm", "qubits", "merger", "budget", "epsilon", "subset_size", "method")
EDGE_KEYS = ("split", "merger", "budget", "epsilon", "source_size", "added_qpu", "method")
STAT_COLS = (
    "n", "mean_shots", "savings_pct", "mean_ideal_tvd", "mean_fixed_ideal_tvd",
    "mean_signed_delta_tvd", "fraction_worsened", "within_relative_1pct_all",
    "within_relative_5pct_all", "early_stop_rate",
    "within_relative_1pct_early", "within_relative_5pct_early",
)


@dataclass(slots=True)
class Running:
    n: int = 0
    shots: float = 0.0
    d: float = 0.0
    baseline: float = 0.0
    delta: float = 0.0
    worse: int = 0
    p1: int = 0
    p5: int = 0
    early: int = 0
    e1: int = 0
    e5: int = 0

    def add(self, shot: int, budget: int, d: float, base: float):
        if shot > budget or shot <= 0:
            raise AssertionError("Invalid executed shots")
        difference = d - base
        is_early = shot < budget
        good1 = difference <= 0.01 * base + 1e-12
        good5 = difference <= 0.05 * base + 1e-12
        self.n += 1
        self.shots += shot
        self.d += d
        self.baseline += base
        self.delta += difference
        self.worse += difference > 1e-12
        self.p1 += good1
        self.p5 += good5
        self.early += is_early
        self.e1 += bool(is_early and good1)
        self.e5 += bool(is_early and good5)

    def result(self, budget):
        return dict(zip(STAT_COLS, (
            self.n, self.shots/self.n,
            100*(1-self.shots/(self.n*budget)),
            self.d/self.n, self.baseline/self.n, self.delta/self.n,
            self.worse/self.n, self.p1/self.n, self.p5/self.n,
            self.early/self.n,
            self.e1/self.early if self.early else "",
            self.e5/self.early if self.early else "",
        )))


@dataclass(slots=True)
class Dispersion:
    """Within one matched replay: spread over ALL subsets of identical size."""
    n: int = 0
    sum_std_fixed_tvd: float = 0.0
    sum_std_policy_tvd: float = 0.0
    sum_range_policy_tvd: float = 0.0
    sum_std_delta_tvd: float = 0.0
    sum_std_executed_shots: float = 0.0

    def add(self, values):
        # values: policy ideal TVD, signed policy-to-fixed TVD, actual shots, fixed TVD
        vals=np.asarray(values,dtype=float)
        self.n+=1
        self.sum_std_fixed_tvd+=float(vals[:,3].std())
        self.sum_std_policy_tvd+=float(vals[:,0].std())
        self.sum_range_policy_tvd+=float(np.ptp(vals[:,0]))
        self.sum_std_delta_tvd+=float(vals[:,1].std())
        self.sum_std_executed_shots+=float(vals[:,2].std())

    def result(self):
        return {"n_replay_units":self.n,
                "mean_within_size_std_fixed_ideal_tvd":self.sum_std_fixed_tvd/self.n,
                "mean_within_size_std_policy_ideal_tvd":self.sum_std_policy_tvd/self.n,
                "mean_within_size_range_policy_ideal_tvd":self.sum_range_policy_tvd/self.n,
                "mean_within_size_std_signed_delta_tvd":self.sum_std_delta_tvd/self.n,
                "mean_within_size_std_executed_shots":self.sum_std_executed_shots/self.n}


@dataclass(slots=True)
class Edge:
    n: int = 0
    ideal_delta_sum: float = 0.0
    shots_delta_sum: float = 0.0
    improvement_count: int = 0

    def add(self, delta_tvd, delta_shots):
        self.n += 1
        self.ideal_delta_sum += delta_tvd
        self.shots_delta_sum += delta_shots
        self.improvement_count += delta_tvd < -1e-12

    def result(self):
        return {"n": self.n, "mean_ideal_tvd_change_on_add": self.ideal_delta_sum/self.n,
                "mean_executed_shots_change_on_add": self.shots_delta_sum/self.n,
                "fraction_adding_qpu_improves_ideal_tvd": self.improvement_count/self.n}


def read_trials(raw, max_subset_size, epsilons):
    """Emit one bounded buffer per matching circuit-seed-budget-replay trial."""
    previous = None
    grouped = {}
    with gzip.open(raw, "rt", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            cell = (r["split"],r["algorithm"],int(r["qubits"]),int(r["dataset_seed"]),
                    int(r["budget"]),int(r["repeat"]))
            if previous is not None and cell != previous:
                yield previous, grouped
                grouped = {}
            previous = cell
            if r["merger"] == "single":
                continue
            subset = tuple(r["subset"].split("+"))
            if subset != tuple(sorted(subset)) or len(subset) != int(r["subset_size"]):
                raise ValueError("Non-canonical subset")
            eps = float(r["epsilon"])
            if eps not in epsilons:
                raise ValueError("Unexpected epsilon")
            tag = (subset,eps,r["merger"])
            by_method = grouped.setdefault(tag,{})
            method = r["method"]
            if method in by_method:
                raise ValueError("Duplicated method within trial")
            by_method[method] = (int(r["shots"]),float(r["ideal_tvd"]))
        if previous is not None:
            yield previous, grouped


def audit_group(by_group, expected_subsets, epsilons, mergers):
    expected = len(expected_subsets)*len(epsilons)*len(mergers)
    if len(by_group) != expected:
        raise ValueError(f"Only {len(by_group)} grouped subsets, expected {expected}")
    for subset in expected_subsets:
        for e in epsilons:
            for merger in mergers:
                methods = by_group.get((subset,e,merger))
                if methods is None or set(methods) != {"F","L","G","H"}:
                    raise ValueError(f"Missing methods for {subset,e,merger}")


def compute(raw, *, max_subset_size=8, epsilons=(.005,.01)):
    if not 2<=max_subset_size<=8:
        raise ValueError("max_subset_size must be in 2..8")
    backends = None
    all_subsets = []
    edges = []
    merged=("uniform","consensus_frozen")
    size_stats=defaultdict(Running)
    subset_stats=defaultdict(Running)
    family_stats=defaultdict(Running)
    workload_stats=defaultdict(Running)
    cluster_stats=defaultdict(Running)
    delta_samples=defaultdict(lambda:array("f"))
    edge_stats=defaultdict(Edge)
    edge_cluster=defaultdict(Edge)
    dispersion_stats=defaultdict(Dispersion)
    count_trials=0
    for trial, records in read_trials(raw,max_subset_size,epsilons):
        split,algorithm,qubits,seed,budget,repeat=trial
        observed=tuple(sorted({q for subset,_,_ in records for q in subset}))
        if backends is None:
            if not observed:
                raise ValueError("No noisy devices in trial")
            # Allow smaller fake devices only for smoke tests.
            if len(observed)==len(NOISY_BACKENDS) and observed!=tuple(sorted(NOISY_BACKENDS)):
                raise ValueError("Unexpected full-campaign noisy backends")
            backends=observed
            effective_max=min(max_subset_size,len(backends))
            all_subsets=[tuple(x) for k in range(2,effective_max+1)
                         for x in combinations(backends,k)]
            edges=[(sub,tuple(sorted((*sub,added))),added)
                   for sub in all_subsets if len(sub)<effective_max
                   for added in backends if added not in sub]
        elif observed!=backends:
            raise ValueError("Backend set changed between workload trials")
        audit_group(records,all_subsets,epsilons,merged)
        across_combinations=defaultdict(list)
        for (subset,eps,merger),by_method in records.items():
            size=len(subset)
            fixed=by_method["F"][1]
            subset_label="+".join(subset)
            for method,(shots,error) in by_method.items():
                common=(split,merger,budget,eps,size,method)
                size_stats[common].add(shots,budget,error,fixed)
                subset_stats[(split,algorithm,merger,budget,eps,subset_label,size,method)].add(
                    shots,budget,error,fixed)
                family_stats[(split,algorithm,merger,budget,eps,size,method)].add(
                    shots,budget,error,fixed)
                workload_stats[(split,algorithm,qubits,merger,budget,eps,size,method)].add(
                    shots,budget,error,fixed)
                cluster_stats[(common,algorithm,qubits)].add(shots,budget,error,fixed)
                across_combinations[(size,eps,merger,method)].append(
                    (error,error-fixed,shots,fixed))
                if method!="F":
                    delta_samples[common].append(error-fixed)
        for (size,eps,merger,method),observations in across_combinations.items():
            dispersion_stats[(split,algorithm,qubits,merger,budget,eps,size,method)].add(
                observations)
        # One matched S -> S + QPU edge per replay and architecture.
        for subset,extended,added in edges:
            for eps in epsilons:
                for merger in merged:
                    left=records[(subset,eps,merger)]
                    right=records[(extended,eps,merger)]
                    for method in ("F","L","G","H"):
                        s0,d0=left[method]
                        s1,d1=right[method]
                        k=(split,merger,budget,eps,len(subset),added,method)
                        edge_stats[k].add(d1-d0,s1-s0)
                        edge_cluster[(k,algorithm,qubits)].add(d1-d0,s1-s0)
        count_trials+=1
        if count_trials%100==0:
            print(f"Analyzed {count_trials} circuit/seed/budget/replay units",flush=True)
    return dict(sizes=size_stats,subsets=subset_stats,families=family_stats,
                workloads=workload_stats,
                clusters=cluster_stats,deltas=delta_samples,edges=edge_stats,
                edge_clusters=edge_cluster,dispersion=dispersion_stats,
                units=count_trials,
                subsets_evaluated=len(all_subsets),nested_edges=len(edges),backends=backends)


SINGLE_KEYS = ("split","backend","algorithm","budget","epsilon","method")
SINGLE_OVERALL_KEYS = ("split","budget","epsilon","method")

def analyze_single(raw, out):
    """Single-QPU F/StableShots controls use exactly the same noisy streams."""
    previous=None
    grouped={}
    single_by_backend=defaultdict(Running)
    single_all=defaultdict(Running)
    rows_count=0
    def finish(key,values):
        nonlocal rows_count
        if key is None:return
        if set(values)!={"F-single","SS-single"}:
            raise ValueError("Missing paired single-QPU control")
        split,algorithm,qubits,backend,budget,repeat,epsilon,seed=key
        fixed=values["F-single"][1]
        for method,(shots,error) in values.items():
            single_by_backend[(split,backend,algorithm,budget,epsilon,method)].add(
                shots,budget,error,fixed)
            single_all[(split,budget,epsilon,method)].add(shots,budget,error,fixed)
        rows_count+=2
    with gzip.open(raw,"rt",newline="",encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["merger"]!="single":continue
            key=(r["split"],r["algorithm"],int(r["qubits"]),r["subset"],
                 int(r["budget"]),int(r["repeat"]),float(r["epsilon"]),int(r["dataset_seed"]))
            if previous!=key:
                finish(previous,grouped)
                previous=key;grouped={}
            if r["method"] in grouped:
                raise ValueError("Duplicate single policy")
            grouped[r["method"]]=(int(r["shots"]),float(r["ideal_tvd"]))
        finish(previous,grouped)
    _csv(out/"single_by_backend.csv",[*SINGLE_KEYS,*STAT_COLS],
         [dict(zip(SINGLE_KEYS,key))|value.result(key[3])
          for key,value in sorted(single_by_backend.items())])
    _csv(out/"single_summary.csv",[*SINGLE_OVERALL_KEYS,*STAT_COLS],
         [dict(zip(SINGLE_OVERALL_KEYS,key))|value.result(key[1])
          for key,value in sorted(single_all.items())])
    return rows_count


def _csv(path,headers,data):
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=headers)
        w.writeheader();w.writerows(data)


def _cluster_intervals(stats, *, nboot=1200):
    bucket=defaultdict(list)
    for (key,alg,qubits),r in stats.items():
        bucket[key].append(r)
    output={}
    rng=np.random.default_rng(20261027)
    for key,groups in bucket.items():
        if len(groups)<2:continue
        n=len(groups)
        means=np.array([g.delta/g.n for g in groups])
        passes=np.array([g.p5/g.n for g in groups])
        shots=np.array([g.shots/g.n for g in groups])
        indexes=rng.integers(0,n,size=(nboot,n))
        ci=np.quantile(means[indexes].mean(axis=1),[.025,.975])
        pass_ci=np.quantile(passes[indexes].mean(axis=1),[.025,.975])
        shot_ci=np.quantile(shots[indexes].mean(axis=1),[.025,.975])
        output[key]={"n_clusters":n,"delta_ci_low":float(ci[0]),"delta_ci_high":float(ci[1]),
                     "within5_ci_low":float(pass_ci[0]),"within5_ci_high":float(pass_ci[1]),
                     "shots_ci_low":float(shot_ci[0]),"shots_ci_high":float(shot_ci[1])}
    return output


def analyze_exhaustive(local:Path, out:Path):
    out.mkdir(parents=True,exist_ok=True)
    config=json.loads((local/"manifest.json").read_text())
    if config.get("subset_mode")!="exhaustive":
        raise ValueError("This analysis requires exhaustive mode")
    max_size=config["max_subset_size"]
    computed=compute(local/"observations.csv.gz",
                     max_subset_size=max_size,epsilons=tuple(config["epsilons"]))
    if config["groups_evaluated"]==88 and computed["units"]!=88*5*config["repeats"]*len(config["budgets"]):
        raise AssertionError("Incomplete 88-group trial coverage")
    if config["source"] != "fixture" and computed["backends"] != tuple(sorted(NOISY_BACKENDS)):
        raise ValueError("Full source-data analysis requires eight canonical noisy backends")
    if config.get("partial") is False and computed["subsets_evaluated"]!=247:
        raise ValueError("Full exploratory study requires all 247 subsets")
    cis=_cluster_intervals(computed["clusters"])
    size_rows=[]
    for key,r in sorted(computed["sizes"].items()):
        delta=np.frombuffer(computed["deltas"].get(key,array("f")),dtype=np.float32)
        size_rows.append(dict(zip(KEYS,key)) | r.result(key[2]) |
                         {"p95_signed_delta_tvd":float(np.quantile(delta,.95)) if len(delta) else "",
                          **cis.get(key,{})})
    columns=[*KEYS,*STAT_COLS,"p95_signed_delta_tvd",
             "n_clusters","delta_ci_low","delta_ci_high","within5_ci_low","within5_ci_high",
             "shots_ci_low","shots_ci_high"]
    _csv(out/"by_subset_size.csv",columns,size_rows)
    single_rows=analyze_single(local/"observations.csv.gz",out)
    if config["partial"] is False:
        expected_single=88*5*len(config["budgets"])*config["repeats"]*len(config["epsilons"])*8*2
        if single_rows!=expected_single:
            raise ValueError(f"Incomplete single QPU controls: {single_rows} vs {expected_single}")
    _csv(out/"by_exact_subset.csv",[*BY_SUBSET_KEYS,*STAT_COLS],
         [dict(zip(BY_SUBSET_KEYS,key))|r.result(key[3])
          for key,r in sorted(computed["subsets"].items())])
    _csv(out/"by_algorithm.csv",[*BY_FAMILY_KEYS,*STAT_COLS],
         [dict(zip(BY_FAMILY_KEYS,key))|r.result(key[3])
          for key,r in sorted(computed["families"].items())])
    _csv(out/"by_algorithm_size.csv",[*BY_WORKLOAD_KEYS,*STAT_COLS],
         [dict(zip(BY_WORKLOAD_KEYS,key))|r.result(key[4])
          for key,r in sorted(computed["workloads"].items())])
    dispersion_keys=("split","algorithm","qubits","merger","budget","epsilon","subset_size","method")
    dispersion_fields=("n_replay_units","mean_within_size_std_fixed_ideal_tvd",
       "mean_within_size_std_policy_ideal_tvd","mean_within_size_range_policy_ideal_tvd",
       "mean_within_size_std_signed_delta_tvd","mean_within_size_std_executed_shots")
    _csv(out/"composition_dispersion.csv",[*dispersion_keys,*dispersion_fields],
         [dict(zip(dispersion_keys,key))|stats.result()
          for key,stats in sorted(computed["dispersion"].items())])
    edge_ci=_cluster_intervals_for_edges(computed["edge_clusters"])
    _csv(out/"marginal_add_one_qpu.csv",[*EDGE_KEYS,
         "n","mean_ideal_tvd_change_on_add","mean_executed_shots_change_on_add",
         "fraction_adding_qpu_improves_ideal_tvd",
         "n_clusters","change_ci_low","change_ci_high"],
         [dict(zip(EDGE_KEYS,key))|r.result()|edge_ci.get(key,{})
          for key,r in sorted(computed["edges"].items())])
    (out/"manifest.json").write_text(json.dumps({
        **config,"analysis":"exhaustive_qpu_subset_sensitivity",
        "distinct_subsets":computed["subsets_evaluated"],
        "nested_add_one_qpu_edges":computed["nested_edges"],
        "matched_trial_units":computed["units"],
        "interpretation":"Exploratory/post-hoc relative degradation vs matched fixed-shot, not operational ideal success",
    },indent=2)+"\n")
    lines=[
        "# RQ1 exhaustive QPU-subset study","",
        f"- Subsets of 8 noisy backends, sizes 2..{max_size}: {computed['subsets_evaluated']}.",
        f"- Nested add-one-device edges: {computed['nested_edges']}.",
        f"- Paired circuit/seed/budget/replay units: {computed['units']}.",
        f"- Full source workloads: {config['groups_evaluated']}.",
        "- This is a post-hoc exploratory extension of the completed RQ1 campaign.",
        "- No stopping or weight selection sees ideal information; ideal is used in evaluation only.",
        "- Relative tolerance compares additional signed TVD to the matched fixed-shot ideal-TVD error.",
        "- F has zero degradation by definition; F tolerance rates are tautological.",
        "- Full-budget trials automatically pass; early-stop conditional rates are reported separately.",
        "- All comparisons of subset sizes hold the TOTAL shot ceiling fixed.",
        "- A larger subset necessarily gets fewer shots per QPU at the same ceiling.",
        "- Marginal QPU changes reflect membership plus altered shot splitting and possibly pilot weights.",
        "","## Held-out frozen consensus, 40k-shot ceiling, epsilon=0.005","",
        "| QPUs | Subsets | F mean TVD | H mean shots | H savings | H signed TVD increase | H within 1% if early | H within 5% if early |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|"
    ]
    for size in range(2,min(max_size,len(computed["backends"]))+1):
        f=next((x for x in size_rows if x["split"]=="test" and
                x["merger"]=="consensus_frozen" and x["budget"]==40000 and
                x["epsilon"]==.005 and x["subset_size"]==size and x["method"]=="F"),None)
        h=next((x for x in size_rows if x["split"]=="test" and
                x["merger"]=="consensus_frozen" and x["budget"]==40000 and
                x["epsilon"]==.005 and x["subset_size"]==size and x["method"]=="H"),None)
        if h is not None and f is not None:
            valid=lambda v:"N/A" if v=="" else f"{v:.1%}"
            lines.append(f"| {size} | {len(list(combinations(range(len(computed["backends"])),size)))} | "
                         f"{f['mean_ideal_tvd']:.5f} | {h['mean_shots']:.0f} | "
                         f"{h['savings_pct']:.1f}% | {h['mean_signed_delta_tvd']:+.6f} | "
                         f"{valid(h['within_relative_1pct_early'])} | "
                         f"{valid(h['within_relative_5pct_early'])} |")
    lines += ["","## Data files","",
        "- by_subset_size.csv: m=2..8, per-policy cost, ideal degradation, tolerance compliance and clustered uncertainty.",
        "- single_summary.csv and single_by_backend.csv: m=1 fixed and StableShots controls (separate stopping rule).",
        "- by_exact_subset.csv: backend combination and algorithm-family breakdown.",
        "- by_algorithm.csv: family-specific m-way sensitivity.",
        "- by_algorithm_size.csv: algorithm/qubit-size-specific m-way sensitivity.",
        "- composition_dispersion.csv: for each workload and subset size, the mean spread across all member combinations in matched replays.",
        "- marginal_add_one_qpu.csv: all paired nested S -> S+q edges; negative ideal-TVD change indicates a fidelity improvement.",
        "- resource_summary.json and resource_timeseries.csv: job and host CPU/RAM instrumentation.",
        "","## Scientific safeguards","",
        "- No oracle best-subset choice: descriptive comparisons only; deployable subset selection requires another independent validation design.",
        "- Different subset sizes share noisy data and overlap; bootstrap by algorithm-size workload, not subset.",
        "- Fixed pilot: 200 shots/QPU; at B=2000 and m>=5 there are fewer than six eligible checks per QPU, so detector-based early stopping cannot occur by construction.",
        "- Streams are synthetic iid resampling from archived noisy fake-device histograms, not live hardware.",
        "- Keep the original RQ1 v1 and relative-degradation v1c results immutable.",
        ""]
    (out/"REPORT.md").write_text("\n".join(lines),encoding="utf-8")
    print("Exhaustive analysis complete:",out,flush=True)


def _cluster_intervals_for_edges(stats, *,nboot=1200):
    bucket=defaultdict(list)
    for (key,alg,qubits),r in stats.items():
        bucket[key].append(r)
    rng=np.random.default_rng(20261027)
    result={}
    for key,groups in bucket.items():
        if len(groups)<2:continue
        n=len(groups)
        vals=np.asarray([g.ideal_delta_sum/g.n for g in groups],dtype=float)
        choices=rng.integers(0,n,size=(nboot,n))
        quant=np.quantile(vals[choices].mean(axis=1),[.025,.975])
        result[key]={"n_clusters":n,"change_ci_low":float(quant[0]),
                     "change_ci_high":float(quant[1])}
    return result
