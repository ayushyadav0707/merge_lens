# MergeLens progress

## Current phase

- **P0 Foundation — DONE on 29 November 2026.** The WSL verifier and preflight passed. The working brief and inventory are agent-approved, dataset terms were reviewed, and the pinned Python interpreter base was built and checked through the runner.
- **P1 FastAPI bug 4 — WAITING-OWNER.** The pinned BugsInPy materials lack a documented rights basis for the planned research use. The case dependency artifact lock and legacy harness smoke test are pending.
- **P2 through P9 — NOT-STARTED.** The gate clock starts with the first actual real case. [Master plan](../MASTER-FULL.md)

## Last verification

On 29 November 2026, `bash scripts/verify_all.sh` at
`7ea7af2ccef50922dcca9ca3b67a1349208a3025` ended in `VERIFIED`.
There were 319 default test passes, 4 live Docker test passes, and 103
mutation checks caught. The verifier reported zero skips, a clean tree,
and no remaining MergeLens containers. The log is
`.pytest_cache/p0-e185bd3/verify-after-p0-7ea7af2.log`.

`bash scripts/preflight.sh` at `e185bd3f7b278f1c516cec5ea05cd36a0305331f`
ended in `READY`. It
reported a reachable local Docker daemon, 16 CPUs, 7.41 GiB RAM, and
948.94 GiB free on both checked storage paths. The bounded TCP probe
succeeded. Logs are in `.pytest_cache/p0-e185bd3/` in the WSL checkout.

## Results and inputs

- **TOY DATA** release `prototype-v0.1` remains at `4876990`. The last
  delivery demo run was `37d113c77d0f441c82ee27dc1228b100`. P0 ran
  verification and an interpreter smoke test. It collected no new
  benchmark measurements. [Toy delivery evidence](STATUS.md#delivery-package)
- The P1 candidate is `fastapi` bug `4` from BugsInPy commit
  `11c5f1eea954a42132cfd06bf257766a7963e0fd`. The ordered queues and gate
  criteria are preserved. [Working brief](substitute-brief.md) · [Candidate inventory](case-inventory.md)
- The local Python 3.8.3 base passed a synthetic runner smoke test.
  The environment record contains the upstream digest, local image ID,
  and recipe hash. [Environment and dependency inputs](environments.md)

## Open blockers and next three actions

1. Obtain applicable written terms for the pinned BugsInPy dataset and
   bundled case materials, or an owner-approved revised pilot with an
   applicable rights basis. [Owner actions](owner-actions.md)
2. Once the dataset condition is cleared, resolve FastAPI bug 4's
   dependencies into a platform-specific artifact lock. Build its case
   image from recorded sources, then verify legacy pytest and coverage
   artifacts on a synthetic fixture through the sandbox.
3. Run the P1 protocol for FastAPI bug 4 with the working brief's
   timeboxes. Preserve either the accepted result or the exclusion and
   its evidence.

The three P0 decisions awaiting owner confirmation or override cover
dataset terms, the working brief and inventory, and the interpreter base.
[Decision log](decision-log.md#agent-decided-benchmark-dataset-terms)
