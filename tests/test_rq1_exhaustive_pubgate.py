"""Frozen RQ1-E six-ceiling publication guard, with original sampled RQ1 intact."""
from __future__ import annotations
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location("dss_runner_for_gate", ROOT/"scripts"/"run_rq1.py")
runner=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(runner)

def parse(monkeypatch, subset_mode, budgets, *extra):
    argv=["run_rq1.py","--dataset","/unused-for-args",
          "--subset-mode",subset_mode,"--run-id","gate-test",
          "--budgets",budgets,"--publish",*extra]
    monkeypatch.setattr(sys,"argv",argv)
    return runner.args_parser()

def test_exhaustive_six_ceilings_publishable(monkeypatch):
    args=parse(monkeypatch,"exhaustive","10000,20000,40000,60000,80000,100000",
               "--workers","16")
    assert args.budgets==[10000,20000,40000,60000,80000,100000]
    assert args.max_subset_size==8 and args.workers==16 and args.repeats==3

@pytest.mark.parametrize("ceilings",[
    "2000,10000,40000",
    "10000,20000,40000",
    "10000,20000,40000,60000,80000",
    "10000,20000,40000,60000,80000,100000,120000"
])
def test_exhaustive_partial_or_old_grid_rejected(monkeypatch,ceilings):
    with pytest.raises(SystemExit) as exc:
        parse(monkeypatch,"exhaustive",ceilings)
    assert exc.value.code==2

def test_original_sampled_rq1_still_publishable(monkeypatch):
    args=parse(monkeypatch,"sampled","2000,10000,40000")
    assert args.budgets==[2000,10000,40000]

def test_exhaustive_cannot_omit_seven_or_eight_qpu_subsets(monkeypatch):
    with pytest.raises(SystemExit) as exc:
        parse(monkeypatch,"exhaustive","10000,20000,40000,60000,80000,100000",
              "--max-subset-size","7")
    assert exc.value.code==2

def test_epsilon_and_repeats_remain_frozen(monkeypatch):
    with pytest.raises(SystemExit):
        parse(monkeypatch,"exhaustive","10000,20000,40000,60000,80000,100000",
              "--repeats","5")
