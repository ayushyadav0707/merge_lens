# MergeLens progress

[Detailed project progress report for 29 November 2026](PROJECT-PROGRESS-2026-11-29.md)

## Current phase

- **P0 Foundation — DONE on 29 November 2026.** The WSL verifier and preflight passed. The working brief and inventory are agent-approved, dataset terms were reviewed, and the pinned Python interpreter base was built and checked through the runner.
- **P1 Black #1493 — DONE on 29 November 2026.** The locked Python 3.8.3 image collected 143 tests. Three fixed baselines passed, and the expected regression passed on the fixed tree and failed on the reversed tree. The accepted run has one positive label in Setting B and none in Setting A, so Setting A metrics are undefined. [Case results](real-case-black-1493.md) · [Full report](../reports/black-1493/REPORT.md)
- **P2 Gate sample — DONE on 29 November 2026.** Five Black and five Poetry cases were accepted from the checksummed PyBugHive queues. All ten produced positives in Setting B. Setting A had no positive cases and its scores are undefined. The coverage reuse and synthetic feasibility checks are recorded separately. [Gate inventory](gate-inventory.md) · [Gate attempts](gate-runs.md) · [Gate preparation](gate-preparation.md)
- **P3 Analysis plan — DONE on 29 November 2026 IST.** The owner moved up the freeze. The plan records the adjusted Setting B primary endpoint and a SHA-256 digest for future runs. [Frozen plan](analysis-plan.md) · [Checksum](analysis-plan.sha256)
- **P4 Gate verdict — ADJUST on 29 November 2026 IST.** Ten cases met the sample minimum. Zero Setting A-positive cases fell below the threshold of six. New cases may proceed under the adjusted plan. [Gate memo](gates/gate-memo.md) · [Deviations](deviations.md)
- **P5 Benchmark enrollment — DONE on 29 November 2026.** The frozen
  cohort contains 51 accepted Setting B cases across Black (25), Poetry
  (3), and pandas (23). The enrollment checkpoint replay matched byte
  for byte. Coverage-based ranking led with a pooled mean APFD of 0.952.
  [Checkpoint](../reports/post-gate-2026-11-29/enrollment/checkpoint.json) ·
  [Attempts](../reports/post-gate-2026-11-29/enrollment/attempts.json) ·
  [Queue ledger](../reports/post-gate-2026-11-29/enrollment/queue-ledger.json)
- **P6 Mutation and ML — DONE on 29 November 2026.** The independent
  Black and pandas corpora produced 19 killed mutants. The frozen
  split supported 28 held-out real cases across Black and Poetry.
  The logistic ranker trailed the coverage baseline by 0.082 pooled
  APFD. The pandas fold was unscorable under the project and time split.
  [Results](RESULTS.md) · [Fixed ranking features](features.md)
- **P8 Reproducibility — DONE on 29 November 2026.** Local tag `study-v0.1`
  points to `ceb392b9e6b5bd10aa47974cb35f0f7f167d126a`.
  The baseline JSON matched byte for byte and the learned model scores
  matched in a clean WSL clone and a fresh archive extraction.
  [Replay instructions](study-replay.md)
- **P9 Advisory agents — DONE on 29 November 2026.** The offline
  LangGraph workflow passed six focused tests. A live check preserved
  the 143-test Black ranking and passed one explicitly selected test
  on the pinned head snapshot. [Advisory workflow](advisory.md)
- **P7 Real CLI — DONE on 29 November 2026.** Both Black diffs ranked deterministically from one pinned coverage base. A clean-checkout replay matched both saved rankings. [Real CLI evidence](gate-preparation.md#real-black-cli-and-coverage-reuse)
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

On 29 November 2026, the clean WSL verifier at
`a985265b6dbc84d90840605c2d3a3ed76c7d03b1` returned `VERIFIED`.
There were 393 default passes, 4 live Docker passes, 127 mutation
checks, zero skips, and no leftover containers. The 15 completed gate
reports regenerated byte for byte. The clean CLI replay matched both
Black rankings and rejected reuse of case-scoped Poetry coverage.
[Verifier log](../reports/gate-2026-11-29/verification.log) ·
[Report replay log](../reports/gate-2026-11-29/report-audit.log)

On 29 November 2026, the clean WSL verifier at
`d65ee870a64f0f4d6d3cd28d1d64605163d4c2b8` returned `VERIFIED`.
There were 387 default passes, 4 live Docker passes and 126 mutation
checks. Both Black rankings matched their saved outputs in the clean
README replay. Logs are under `.pytest_cache/gate-2026-11-29/`.

On 29 November 2026, `bash scripts/verify_all.sh` at
`2f53daff75913be50f391e47a1b5f5a798d247b4` ended in `VERIFIED`.
There were 383 default test passes, 4 live Docker test passes, and 126
mutation checks caught. The verifier reported zero skips, a clean tree,
and no remaining MergeLens containers. The log is
`.pytest_cache/replacement-black-1493-f8xhdbtx/verify-2f53daf.log`.
The generated staged case report replay passed earlier at `0288e0d` and wrote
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
- Black #1493 replaces FastAPI bug 4 for P1. The pinned BugsInPy materials
  and their unresolved terms remain recorded with the earlier candidate
  inventory. Black and Poetry are prospects for a licensed gate queue.
  [Replacement pilot](replacement-pilot.md) · [Working brief](substitute-brief.md) · [Earlier inventory](case-inventory.md)
- The local Python 3.8.3 base passed a synthetic runner smoke test.
  The environment record contains the upstream digest, local image ID,
  and recipe hash. [Environment and dependency inputs](environments.md)
- Synthetic harness run `smoke-after-s_65gfqb` passed on pytest 5.4.3,
  pytest-cov 2.9.0 and Coverage 5.1. Case dependency metadata run
  `case-metadata-7wpj45yf` identified the FastAPI/Starlette pin conflict
  and 11 pins without target wheels. [P1 evidence](environments.md#p1-legacy-harness)

## Open blockers and next three actions

1. Continue the pinned pandas, Black, and Poetry queues toward 50 new
   Setting B-positive cases across three projects. Retain all exclusions.
2. Audit native binaries against each case's fixed and parent source.
   Retain the publisher's pinned pytest scope for pandas cases.
3. Replay baseline statistics from a clean checkout. Evaluate any
   eligible mutation-trained ranker using the frozen project-and-time
   split. [Frozen plan](analysis-plan.md)

Decisions awaiting owner confirmation or override cover dataset terms,
the working brief and inventory, the interpreter base, legacy harness
artifact sources, P1 dependency snapshot handling, Setting A with
source-only reverse patches, pinned snapshot and patch provenance,
pilot cost measurement scope, offline pilot case inputs, offline
dependency locks from local wheels, offline source wheel builds,
the pinned toolchain for the generated native wheel, offline
image assembly from a verified lock, staged archive reporting, and the
licensed replacement and its explicit syntax fixture list.
[Decision log](decision-log.md#agent-decided-black-replacement-pilot-source)
