from types import SimpleNamespace
from pathlib import Path

import pytest

from scripts.run_rq2_campaign import (
    Task, configuration, expected_rows, tasks, validate_configuration,
    validate_manifest,
)

DATA="/raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu"


def args(**overrides):
    values=dict(campaign_id="rq2-exhaustive-v1",dataset=Path(DATA),
        group_start=0,group_stop=88,subset_start=0,subset_stop=255,
        chunk_size=16,budgets="10000,20000,40000,60000",repeats=3,
        epsilons="0.005,0.01",patience="3,5",seed=20261029,
        record_traces=False)
    values.update(overrides)
    return SimpleNamespace(**values)


def test_full_design_coverage_without_repetitions():
    config=configuration(args())
    validate_configuration(config)
    plan=tasks(config)
    assert len(plan)==88*16
    assert plan[0]==Task(0,0,16,"rq2-exhaustive-v1-g000-s000-016")
    assert plan[-1]==Task(87,240,15,"rq2-exhaustive-v1-g087-s240-255")
    assert sum(expected_rows(config,task) for task in plan)==52588800
    for group in range(88):
        covered=[x for task in plan if task.group==group
                   for x in range(task.start,task.start+task.count)]
        assert sorted(covered)==list(range(255))
        assert len(covered)==len(set(covered))


def test_bounded_stress_subset_counts():
    config=configuration(args(group_start=10,group_stop=11,
        subset_start=254,subset_stop=255,chunk_size=1,
        budgets="60000",repeats=1))
    plan=tasks(config)
    assert len(plan)==1
    assert expected_rows(config,plan[0])==200


def test_only_singleton_controls():
    config=configuration(args(group_stop=1,subset_stop=8,chunk_size=8,
        budgets="10000",repeats=1,epsilons="0.005",patience="3,5"))
    assert expected_rows(config,tasks(config)[0])==8*5*1*1*2*3


def test_manifest_coverage_and_config_tampering():
    config=configuration(args(group_stop=1,subset_start=254,
        subset_stop=255,chunk_size=1,budgets="60000",repeats=1))
    task=tasks(config)[0]
    metadata=dict(run_id=task.run_id,group_index=task.group,
        subset_start=task.start,subset_count=task.count,
        subset_end_exclusive=task.start+task.count,
        source_commit=config["source_commit"],source_qpus=8,
        selected_subsets=task.count,source_seeds_evaluated=5,
        groups_evaluated=1,budgets=config["budgets"],repeats=1,
        epsilons=config["epsilons"],patience=config["patience"],
        mergers=config["mergers"],policies=config["policies"],
        seed=config["seed"],record_traces=False,
        observations=200,status="complete")
    validate_manifest(metadata,config,task)
    for field,bad in (("status","incomplete"),("observations",199),
        ("record_traces",True),("source_commit","incorrect"),
        ("subset_start",0)):
        changed=dict(metadata);changed[field]=bad
        with pytest.raises(ValueError):
            validate_manifest(changed,config,task)


@pytest.mark.parametrize("field,value",[
    ("group_stop",89),("subset_stop",256),("chunk_size",0),
    ("campaign_id","../unsafe"),("repeats",0),("budgets","10001")
])
def test_invalid_campaign_specs_rejected(field,value):
    config=configuration(args(**{field:value}))
    with pytest.raises(ValueError):
        validate_configuration(config)
