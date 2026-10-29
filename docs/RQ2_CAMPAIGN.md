# RQ2 campaign controller — plan, execute, resume

Status: introduced after 28 DGX tests and a successful audited
14-qubit/eight-QPU B=60k source smoke. The campaign code itself must be
validated on the DGX before any full-grid execution.

The controller in \`scripts/run_rq2_campaign.py\` is **PLAN ONLY** unless
\`--execute\` is specified. In execution mode it handles **at most one new
shard by default**, and can be restarted with the same exact arguments.
Each shard first executes \`scripts/run_rq2.py\` with all factorial cells,
structurally audits the CSV, archives all produced raw files losslessly,
and pushes its own archive directly to \`main\`. It never invokes GitHub
Actions or opens a PR.

With chunk-size 16, the full design spans **1,408 shards** (88 groups ×
16 subset blocks), **all 255 nonempty subsets per group**, and
**52,588,800 raw observation records**. Singletons are one-policy
controls; the other 247 subsets use all four allocation schedulers.

## Validation on DGX

\`\`\`bash
cd /raid/g.bisicchia/dstableshots
source .venv/bin/activate
git switch main
git pull --ff-only origin main
python -m compileall -q src scripts tests
python -m pytest -q tests/test_rq2_campaign.py tests/test_rq2_audit.py \
 tests/test_rq2_core.py tests/test_raw_archive.py
\`\`\`

## Safe full-grid PLAN ONLY (no QPU replay)

\`\`\`bash
python scripts/run_rq2_campaign.py \
 --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
 --campaign-id rq2-exhaustive-v1
\`\`\`

Expected **1,408 shards**, **52,588,800 observations**, and mode
\`PLAN-ONLY\`. Does not allocate output folders or push anything.

## Single bounded end-to-end orchestration test

\`\`\`bash
python -u scripts/run_rq2_campaign.py \
 --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
 --campaign-id rq2-campaign-pilot-g10-8qpu \
 --group-start 10 --group-stop 11 \
 --subset-start 254 --subset-stop 255 --chunk-size 1 \
 --budgets 60000 --repeats 1 \
 --execute --max-new-shards 1
\`\`\`

That **new campaign ID** intentionally runs a new deterministic source
replay (not a rerun of existing benchmark \`rq2-benchmark-ae14-8qpu-60k\`);
it checks the orchestration pipeline using the full four-detector grid.
Expected: 200 observations with new source-stream seed derivation bound
to the same global seed and ceiling, then automatic SHA-256-verified
raw publication.

Run the identical command again to verify resume skips the archived
completed shard. It should do no scientific replay and no new commit.

## Full execution, only after pilot and storage gates

Once scale/throughput benchmarks and full-run source checks pass, run:

\`\`\`bash
python -u scripts/run_rq2_campaign.py \
 --dataset /raid/g.bisicchia/qsimbenchplusplus-data/mqt_4_14_cpu \
 --campaign-id rq2-exhaustive-v1 \
 --execute --max-new-shards 1
\`\`\`

That command runs and auto-publishes **one** missing shard per
invocation. Increase \`--max-new-shards\` deliberately to run several
sequentially. \`--max-new-shards 0\` processes every remaining shard
without a cap and should **not** be used before completion of the
separate capacity and resumability checks.

Progress journal and pinned design/code blobs reside in ignored
\`outputs/rq2_campaigns/<campaign-id>/\`; existing RQ1/E data and
untracked run logs are not touched. A campaign ID cannot be reused with
a different design or source-code blob. New Git raw-archive commits
do not change those code blobs.

## Recovery and safety

Each planned shard has deterministic run ID
\`<campaign-id>-gNNN-sNNN-NNN\` and subset interval \`[start,stop)\`.
A restarted controller:

- skips archived, checksum-verified, *already published* shards;
- finishes archival without resimulation when a source output's manifest
  says \`complete\` and its structural audit passes;
- publishes already packaged but uncommitted archives without replay;
- fails closed for incomplete, corrupted or incompatible outputs;
- refuses execution outside clean, remote-synchronized \`main\`.

If a Git push fails after writing a results commit, **do not rerun**.
Inspect \`git status -sb\` and safely push the local commit to
\`origin main\`, then resume. The archiver never force-pushes.

No concurrent campaign controllers sharing a campaign ID (nonblocking
file lock); the raw publisher also serializes operations within the
Git working tree. Avoid running independent raw publishers concurrently.
