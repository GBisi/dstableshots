"""Git publication regression: recover a non-fast-forward without force pushing.

Uses local temporary bare repositories: no network access or user credentials.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from dstableshots.rq1_publish import publish_results


def git(cwd: Path, *args: str, check=True):
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    if check:
        assert result.returncode == 0, (args, result.stderr)
    return result


@pytest.fixture
def prepared(tmp_path):
    remote=tmp_path/"remote.git"
    remote.mkdir()
    git(remote,"init","--bare","--initial-branch=main")
    seed=tmp_path/"seed"
    seed.mkdir()
    git(seed,"init","-b","main")
    git(seed,"config","user.email","test@example.invalid")
    git(seed,"config","user.name","DSS Fixture")
    (seed/"README.md").write_text("initial\n")
    git(seed,"add","README.md")
    git(seed,"commit","-m","initial")
    git(seed,"remote","add","origin",str(remote))
    git(seed,"push","-u","origin","main")
    left=tmp_path/"left"
    right=tmp_path/"right"
    git(tmp_path,"clone",str(remote),str(left))
    git(tmp_path,"clone",str(remote),str(right))
    for repo in (left,right):
        git(repo,"config","user.email","test@example.invalid")
        git(repo,"config","user.name","DSS Fixture")
    return left,right,remote


def test_publishes_when_remote_is_current(prepared):
    left,_,remote=prepared
    target=left/"results"/"rq1_exhaustive"/"test_run"
    target.mkdir(parents=True)
    (target/"REPORT.md").write_text("scientific results\n")
    sha=publish_results(left,target)
    assert len(sha)==40
    assert git(left,"status","--porcelain").stdout.strip()==""
    assert "scientific results" in git(remote,"show","main:results/rq1_exhaustive/test_run/REPORT.md").stdout


def test_rebases_only_results_commit_after_remote_advances(prepared):
    left,right,remote=prepared
    new_docs=right/"docs"
    new_docs.mkdir()
    (new_docs/"concurrent.md").write_text("advanced\n")
    git(right,"add","docs/concurrent.md")
    git(right,"commit","-m","concurrent doc")
    git(right,"push","origin","main")
    target=left/"results"/"rq1_exhaustive"/"test_run"
    target.mkdir(parents=True)
    (target/"REPORT.md").write_text("all observations\n")
    sha=publish_results(left,target)
    assert sha==git(remote,"rev-parse","main").stdout.strip()
    assert "all observations" in git(remote,"show","main:results/rq1_exhaustive/test_run/REPORT.md").stdout
    assert "advanced" in git(remote,"show","main:docs/concurrent.md").stdout
    assert git(left,"status","--porcelain").stdout.strip()==""


def test_rejects_divergent_local_commits_without_discarding_results(prepared):
    left,right,remote=prepared
    (left/"local.txt").write_text("unpublished work\n")
    git(left,"add","local.txt")
    git(left,"commit","-m","local work")
    (right/"concurrent.txt").write_text("remote update\n")
    git(right,"add","concurrent.txt")
    git(right,"commit","-m","remote update")
    git(right,"push","origin","main")
    target=left/"results"/"rq1_exhaustive"/"diverged"
    target.mkdir(parents=True)
    (target/"REPORT.md").write_text("do not lose me\n")
    with pytest.raises(RuntimeError,match="Refusing automatic history rewrite"):
        publish_results(left,target)
    assert "do not lose me" in git(left,"show","HEAD:results/rq1_exhaustive/diverged/REPORT.md").stdout
    assert "remote update" in git(remote,"show","main:concurrent.txt").stdout
