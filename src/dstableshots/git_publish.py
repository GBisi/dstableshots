"""Shared DSS result publication for RQ0, RQ1, RQ2, and future studies.

If remote main advanced during a long run, rebase ONLY the just-created
results commit, provided its old parent is an ancestor of the new remote
tip. Never force-push, rewrite earlier local work, or discard local results.
"""
from __future__ import annotations

import subprocess
from pathlib import Path


def git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    result = subprocess.run(
        ["git", *args], cwd=root, check=False, text=True, capture_output=True
    )
    if check and result.returncode != 0:
        raise RuntimeError(
            f"git {' '.join(args)} failed (exit={result.returncode}): "
            + (result.stderr or result.stdout).strip()
        )
    return result


def publish_results(root: Path, directory: Path, *, remote: str = "origin",
                    commit_message: str | None = None) -> str:
    root = root.resolve()
    directory = directory.resolve()
    try:
        relative = directory.relative_to(root).as_posix()
    except ValueError as error:
        raise ValueError("Results directory must be inside the Git repository") from error
    if not directory.is_dir():
        raise FileNotFoundError(directory)
    branch = git(root,"symbolic-ref","--quiet","--short","HEAD").stdout.strip()
    if not branch:
        raise RuntimeError("Results require a checked-out branch (not detached HEAD)")
    if git(root,"status","--porcelain","--untracked-files=no").stdout.strip():
        raise RuntimeError("Tracked files are modified; refusing automatic publication")
    parent_sha=git(root,"rev-parse","HEAD").stdout.strip()
    git(root,"add","--",relative)
    if not git(root,"diff","--cached","--name-only").stdout.strip():
        raise RuntimeError(f"No new results to commit in {relative}")
    git(root,"commit","-m",commit_message or f"results: publish {directory.name}")
    commit_sha=git(root,"rev-parse","HEAD").stdout.strip()
    branch_ref=f"HEAD:refs/heads/{branch}"

    attempt=git(root,"push",remote,branch_ref,check=False)
    if attempt.returncode==0:
        return commit_sha

    # The push may have failed for many reasons. Fetching determines whether
    # it can safely be fixed as a non-fast-forward due to remote advancement.
    try:
        git(root,"fetch",remote,
            f"refs/heads/{branch}:refs/remotes/{remote}/{branch}")
    except RuntimeError as error:
        raise RuntimeError(
            "Results are safely committed locally, but push failed and the "
            "remote could not be fetched. Original push: "
            + (attempt.stderr or attempt.stdout).strip()
        ) from error

    target=f"refs/remotes/{remote}/{branch}"
    ancestor=git(root,"merge-base","--is-ancestor",parent_sha,target,check=False)
    n_commits=git(root,"rev-list","--count",f"{parent_sha}..HEAD").stdout.strip()
    current=git(root,"rev-parse","HEAD").stdout.strip()
    if ancestor.returncode!=0 or n_commits!="1" or current!=commit_sha:
        raise RuntimeError(
            "Results were committed locally, but remote is divergent or "
            "unrelated local commits are present. Refusing automatic history "
            "rewrite; inspect 'git status -sb' and 'git log --oneline --all -8'. "
            "Original push: " + (attempt.stderr or attempt.stdout).strip()
        )
    rebased=git(root,"rebase","--onto",target,parent_sha,check=False)
    if rebased.returncode!=0:
        # Preserve the original unpublished results commit. Any inability to
        # abort is surfaced and must be handled manually.
        aborted=git(root,"rebase","--abort",check=False)
        if aborted.returncode!=0:
            raise RuntimeError(
                "Automatic rebase conflicted and could not be aborted. "
                "Inspect Git state; do not force-push. "
                + (rebased.stderr or rebased.stdout).strip()
            )
        raise RuntimeError(
            "Automatic rebase conflicted. Original local results commit "
            f"{commit_sha} remains on {branch}. Resolve manually, no force-push. "
            + (rebased.stderr or rebased.stdout).strip()
        )
    retried=git(root,"push",remote,branch_ref,check=False)
    if retried.returncode!=0:
        raise RuntimeError(
            "Results rebase succeeded but push failed again. Local results "
            "remain committed. Possible authentication, permissions or a "
            "concurrently updated remote: "
            + (retried.stderr or retried.stdout).strip()
        )
    return git(root,"rev-parse","HEAD").stdout.strip()
