# MergeLens prototype submission

## What was built

MergeLens ranks Python tests from stored fixed-revision coverage and history,
then explains the order. The toy benchmark creates cases, saves rankings
before collecting changed outcomes, and exports Markdown and JSON results.
The offline demo runs the benchmark, exercises repeat ranking, and exports a
report. [Run the prototype](../README.md)

## What was verified

In Ubuntu WSL, `bash scripts/verify_all.sh` in a clean local clone ended
in **`VERIFIED`** with **319 default tests, 4 live Docker tests, and 103
mutation checks**. The run had zero skips, a clean worktree, and no leftover
MergeLens containers. Offline installation in the plain clone failed at the
missing wheelhouse. The README's copy, checksum, and sync steps restored the
required local inputs. The delivery also requires the existing local Docker
image. [Verification details](STATUS.md#delivery-package)

## What was measured

`bash scripts/demo.sh` accepted all 12 **TOY DATA** cases. The two rankings
for the selected toy case were byte-identical, and the report command wrote
Markdown and JSON. MergeLens generated fixtures in which the relevant tests
directly cover the changed functions, so a high coverage-based score is
expected. Recall@K, recall at time budget, time to first failure, and
missed-failure rate remain **PROVISIONAL**. Real-repository ranking quality
remains unmeasured. [TOY DATA results](TOY-RESULTS.md) · [Limitations](LIMITATIONS.md)

## Real-case outcome and pending work

FastAPI bug 4 was skipped before setup because the substitute brief is a
draft and the dataset licence remains unverified. The delivery has toy
measurements. The 21-day gate, real benchmark, mutation setting, ML ranker,
and agent layer remain pending. [Blocker record](BLOCKERS.md#real-case-delivery-outcome)

## Owner decisions

1. Confirm whether the submission requires a reproduced real case.
2. If it does, resolve dataset terms or approve an alternative, then review
   and approve the brief, pinned case inventory, first case, and any
   required build-time network access.
3. Own the analysis-plan freeze, gate decision, and later third-project
   selection. [Readiness checklist](next-steps-real-cases.md)
