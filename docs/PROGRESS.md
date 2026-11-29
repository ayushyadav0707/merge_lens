# MergeLens progress

## Current phase

- **P0 Foundation — DONE on 29 November 2026.** The WSL verifier and preflight passed. The working brief and inventory are agent-approved, dataset terms were reviewed, and the pinned Python interpreter base was built and checked through the runner.
- **P1 FastAPI bug 4 — WAITING-OWNER.** The pinned BugsInPy materials lack a documented rights basis for the planned research use. The locked Python 3.8.3 test harness passed its synthetic smoke test. The case dependency snapshot has incompatible pins and needs a separate resolved artifact lock.
- **P2 through P9 — NOT-STARTED.** The gate clock starts with the first actual real case. [Master plan](../MASTER-FULL.md)
- Independent P2 preparation verified Setting A eligibility on a
  source-only patch in the generated `source-only` fixture and live
  **TOY DATA** smoke `source-only-docker-nyu00h0l`. The live smoke
  reproduced one positive in Setting A and two in Setting B. Its receipt
  is under `.pytest_cache/p1-legacy-5isb3xal/`. [Setting A decision](decision-log.md#agent-decided-setting-a-with-source-only-reverse-patches)
- P1 preparation added pinned snapshot checks and a reverse patch
  receipt. Synthetic regressions under `.pytest_cache/p1-revision-proof/`
  verified rejection of changed inputs and wrong buggy source before
  their outcomes could be used. [Provenance decision](decision-log.md#agent-decided-pinned-pilot-snapshots-and-patch-provenance)
- Per-command wall times and per-case cost receipts passed scripted
  verification for accepted and excluded outcomes. **TOY DATA** run
  `toy-case-cost-oo8kgdmq` completed case `toy-02` in 22.50 seconds with
  22.37 seconds in the sandbox runner and 740,168 logical artifact bytes.
  Its `smoke-result.json` is under `.pytest_cache/p1-revision-proof/`.
  [Cost decision](decision-log.md#agent-decided-pilot-cost-measurement-scope)
- The offline staged pilot path archived a generated single-case run on
  the locked Python 3.8.3 harness. **TOY DATA** run `legacy-znx9t4c3`
  recorded two positives in Setting A and three in Setting B. Local
  evidence and the replay script are under `.pytest_cache/p1-staged-pilot/`.
  [Staged case procedure](next-steps-real-cases.md#offline-single-case-execution)
- Offline wheel resolution and hash-verified replay passed on the
  Python 3.8.3 harness with generated inputs in `legacy-lock-f6a96b2`.
  Its lock, replay receipt and negative cases are under
  `.pytest_cache/p1-wheel-lock/`. [Offline lock workflow](environments.md#offline-case-dependency-locks)
- Generated archive run `legacy-source-c09fcc8` built and replayed a
  pure-Python wheel from a pinned backend. The `cli-zip-build` run
  produced identical wheel bytes from a ZIP. Local logs and receipts
  are under `.pytest_cache/p1-source-wheels/`.
  [Offline source builds](environments.md#offline-source-wheel-builds)
- Generated run `native-and-legacy-58ff6d6` built and replayed a `cp38` C-extension
  wheel with a pinned native toolchain. The extension returned `42` on
  Python 3.8.3, and `cli-native` produced the same wheel bytes. Evidence
  is under `.pytest_cache/p1-native-wheel/`.
  [Offline native builds](environments.md#offline-native-wheel-smoke)
- **TOY DATA** run `runtime-smoke-n565y4f5` assembled a local
  Python 3.8.3 image from 13 verified wheels. The native import,
  pytest observation and per-test coverage export passed. The same
  image passed the complete generated staged case
  `assembled-pilot-w30lp5ow` with two Setting A positives and three
  Setting B positives. [Runtime image assembly](environments.md#offline-runtime-image-assembly)
- The pilot report exporter regenerated Markdown and JSON from
  `assembled-pilot-w30lp5ow`. Repeat reports matched byte for byte,
  and the source archive hashes matched their pre-export values.
  [Case report procedure](next-steps-real-cases.md#report-a-completed-staged-case)

## Last verification

On 29 November 2026, `bash scripts/verify_all.sh` at
`0288e0ddb04c0c990ff14112cfa3932aa47a32d5` ended in `VERIFIED`.
There were 380 default test passes, 4 live Docker test passes, and 124
mutation checks caught. The verifier reported zero skips, a clean tree,
and no remaining MergeLens containers. The log is
`.pytest_cache/p1-case-report/verify-0288e0d.log`. The staged case
report replay passed separately on the same commit and wrote
`.pytest_cache/p1-case-report/report-0288e0d/`.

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
- Synthetic harness run `smoke-after-s_65gfqb` passed on pytest 5.4.3,
  pytest-cov 2.9.0 and Coverage 5.1. Case dependency metadata run
  `case-metadata-7wpj45yf` identified the FastAPI/Starlette pin conflict
  and 11 pins without target wheels. [P1 evidence](environments.md#p1-legacy-harness)

## Open blockers and next three actions

1. Obtain applicable written terms for the pinned BugsInPy dataset and
   bundled case materials, or an owner-approved revised pilot with an
   applicable rights basis. [Owner actions](owner-actions.md)
2. Once the dataset condition is cleared, inspect FastAPI bug 4's package
   metadata and resolve the snapshot conflict prospectively. Record
   compatibility decisions, prepare the approved source wheels with
   recorded build tools where needed, and assemble the case image from
   the replayed lock.
3. Stage the approved case inputs under the working brief's timeboxes.
   Verify the expected regression node and explicit test paths, then use
   the offline pilot entry point to archive the result and evidence.
   Export the case report from the completed archive.

Decisions awaiting owner confirmation or override cover dataset terms,
the working brief and inventory, the interpreter base, legacy harness
artifact sources, P1 dependency snapshot handling, Setting A with
source-only reverse patches, pinned snapshot and patch provenance,
pilot cost measurement scope, offline pilot case inputs, offline
dependency locks from local wheels, offline source wheel builds,
the pinned toolchain for the generated native wheel, offline
image assembly from a verified lock, and staged archive reporting.
[Decision log](decision-log.md#agent-decided-replay-reports-from-completed-staged-archives)
