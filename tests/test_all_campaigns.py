"""Focused preflight checks for exhaustive two-stage campaign machinery."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scripts import run_all_campaigns as campaign
from scripts import analyze_all_campaigns as analysis


def test_full_plan_counts_and_per_shard_progress():
    rq0, confirm = campaign.plan("dss-fixture")
    assert len(rq0) == 88
    assert len(confirm) == 88 * 16
    assert [s.group for s in rq0] == list(range(88))
    assert rq0[0].prefix.startswith("[001.14% RQ0v2]")
    assert rq0[-1].prefix.startswith("[100.00% RQ0v2]")
    assert confirm[0].prefix.startswith("[000.07% Confirmation]")
    assert confirm[-1].prefix.startswith("[100.00% Confirmation]")
    assert sum(campaign.expected_confirmation_rows(s) for s in confirm) == 31553280
    assert len(set(s.run_id for s in rq0 + confirm)) == len(rq0) + len(confirm)
    for group in range(88):
        covered = [s for s in confirm if s.group == group]
        assert covered[0].start == 0
        assert covered[-1].end == 255
        assert all(a.end == b.start for a,b in zip(covered,covered[1:]))


def test_provenance_rejects_old_source_and_accepts_attested_distinct_source(tmp_path):
    old=tmp_path / "old";old.mkdir()
    fresh=tmp_path / "fresh";fresh.mkdir()
    for subdir in ("tables/runs","tables/counts_long","artifacts/runs"):
        (fresh/subdir).mkdir(parents=True)
    attested = dict(source_id="c"*40,independent_new_campaign=True,
                    different_logical_circuits_or_noise=True,
                    algorithm_size_groups=88,seeds_per_group=5,noisy_backends=8,
                    generation_details="New independent circuit instances / noise models",
                    reference_provenance="Saved originals and exact noiseless simulation")
    source=tmp_path/"new_source.json"
    source.write_text(json.dumps(attested))
    args=SimpleNamespace(rq0_dataset=old,confirmation_dataset=fresh,
                         confirmation_provenance=source)
    info=campaign.verify_provenance(args)
    assert info["source_id"] == "c"*40
    args.confirmation_dataset=old
    with pytest.raises(ValueError,match="reuse"):
        campaign.verify_provenance(args)
    args.confirmation_dataset=fresh
    attested["source_id"]=campaign.PINNED
    source.write_text(json.dumps(attested))
    with pytest.raises(ValueError,match="not independent"):
        campaign.verify_provenance(args)


def test_independent_data_is_explicitly_attested_not_inferred(tmp_path):
    old=tmp_path/"old";old.mkdir()
    fresh=tmp_path/"fresh";fresh.mkdir()
    for name in ("tables/runs","tables/counts_long","artifacts/runs"):
        (fresh/name).mkdir(parents=True)
    meta=dict(source_id="a"*40,independent_new_campaign=True,
              different_logical_circuits_or_noise=False,
              algorithm_size_groups=88,seeds_per_group=5,noisy_backends=8,
              generation_details="reused circuits",reference_provenance="exact")
    path=tmp_path/"source.json";path.write_text(json.dumps(meta))
    args=SimpleNamespace(rq0_dataset=old,confirmation_dataset=fresh,
                         confirmation_provenance=path)
    with pytest.raises(ValueError,match="different_logical_circuits_or_noise"):
        campaign.verify_provenance(args)


def test_stat_separates_absolute_fidelity_from_preservation():
    a=analysis.Stat()
    a.add(.06,shots=10000)
    a.add(.04,shots=10000)
    assert a.n==2 and a.target==1
    assert a.mean()==pytest.approx(.05)
    b=analysis.Stat()
    b.add(.001,shots=6000,baseline=.2,budget=10000,quantile=True)
    b.add(.02,shots=10000,baseline=.2,budget=10000,quantile=True)
    assert b.n==2 and b.early==1
    assert b.good1==1 and b.good5==1
    assert b.early5==1
    assert b.p95()==pytest.approx(.02,abs=.0001)


def test_shard_run_ids_never_contain_path_fragments():
    a,b=campaign.plan("dss-safe_20261106")
    for shard in a+b:
        assert "/" not in shard.run_id and ".." not in shard.run_id
        assert len(shard.run_id)<100
