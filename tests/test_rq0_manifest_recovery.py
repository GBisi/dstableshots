"""Regression for RQ0 v2 shards completed before singleton audit repair."""
import json

import pytest
from scripts import run_all_campaigns as campaign


def test_completed_rq0_manifest_without_single_count(tmp_path, monkeypatch):
    shard=campaign.plan("dss-test")[0][0]
    path=tmp_path/"existing"
    path.mkdir()
    manifest={
        "run_id": shard.run_id,
        "dataset_archive_commit": campaign.PINNED,
        "study": "v2", "status": "complete",
        "group_index": shard.group, "groups_evaluated": 1,
        "scenarios": 5 * 247 * 2 * 6 * 3,
        "observations": campaign.RQ0_EXPECTED_PER_GROUP,
        "min_subset": 2, "max_subset": 8,
        "budgets": list(campaign.RQ0_BUDGETS),
        "repeats": 3, "lambda_consensus": 5.0, "shrinkage": 0.5
    }
    (path/"manifest.json").write_text(json.dumps(manifest))
    calls=[]
    monkeypatch.setattr(campaign,"audit_rq0_rows",
                        lambda filename,task: calls.append((filename,task)))
    assert campaign.validate_output(shard,path,campaign.PINNED)["observations"]==178560
    assert len(calls)==1
    manifest["observations"]-=4
    (path/"manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError,match="observations mismatch"):
        campaign.validate_output(shard,path,campaign.PINNED)
    manifest["observations"]=178560
    manifest["single_observations"]=719
    (path/"manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError,match="singleton count conflicts"):
        campaign.validate_output(shard,path,campaign.PINNED)
