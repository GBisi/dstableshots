# Git publication contract for all DSS experiments

**Applies to RQ0, RQ1, RQ1-E, RQ2, and later research scripts.**

All experimental scripts that implement a `--publish` flag must call
`dstableshots.git_publish.publish_results` rather than embedding subprocess
Git commands. The old `dstableshots.rq1_publish` remains a compatibility import
but is **not** the preferred interface for new code. The repository contract
test `tests/test_git_publication_contract.py` checks every `scripts/run_rq*.py`.

Example for a future RQ2 runner, **after** completing the experiment and
validating scientific coverage:

~~~python
from dstableshots.git_publish import publish_results

commit_sha = publish_results(
    ROOT,
    ROOT / "results" / "rq2" / run_id,
    commit_message=f"results(rq2): publish {run_id}",
)
print("Published:", commit_sha)
~~~

Safeguards in the shared publisher:

- Stage only the selected compact results folder. A clean tracked worktree is required.
- Commit results locally before pushing, preserving the result even if networking fails.
- Attempt the standard push first. If rejected, fetch the current branch.
- Rebase **only the new results commit**, and only if the old HEAD is an ancestor
  of the updated upstream branch and exactly one local commit was added.
- Retry one normal push. Never use `--force` or discard unrelated local commits.
- If authentication, network, permissions, history divergence, or a rebase
  conflict prevents safe recovery, leave the local results commit intact and
  show an actionable error. The remote can also advance a second time, so no
  software can guarantee successful push under every concurrent update.

**Recommended development check**

~~~bash
python -m pytest -q tests/test_rq1_publish.py tests/test_git_publication_contract.py
~~~

**Operational advice:** `git pull --ff-only` before launching a long job;
do not edit tracked repository files during a job running with `--publish`.
Use unique run IDs, never overwrite completed results. A shared server's
disk-space and permission problems are distinct from Git non-fast-forward
issues and must still be monitored.
