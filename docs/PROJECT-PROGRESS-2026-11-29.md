# MergeLens project progress report

**29 November 2026, 17:47 IST checkpoint** · **Prototype handoff verified** · **Full project in progress**

The prototype submission ZIP is ready for local handoff. The research
benchmark has **30 of the target 50 accepted post-gate Setting B cases**
across Black, Poetry and pandas. The post-gate results still need 20 more
accepted cases to meet the target. The mutation-trained model evaluation,
final reproducibility package and advisory agent layer remain open.

## Completed work and remaining phases

| Phase | Status | Result or work remaining |
| --- | --- | --- |
| P0 Foundation | Complete | Offline verification, environment preflight, runner limits, dataset terms and the working brief were recorded. |
| P1 Real pilot | Complete | Black #1493 reproduced under its pinned Python 3.8.3 image. Each of three fixed baselines passed 143 tests. The focused regression passed on fixed source and failed on the reversal. There was one Setting B positive and zero Setting A positives. |
| P2 Gate sample | Complete | Five Black and five Poetry cases were accepted. All ten yielded Setting B positives. Setting A yielded zero. The coverage-reuse check and one synthetic mutation feasibility pilot also completed. |
| P3 Analysis freeze | Complete | The analysis plan froze on 29 November. It specifies Setting B APFD, relative cutoffs, seeded case-level bootstrap intervals and the project-and-time split. |
| P4 Gate decision | Complete, ADJUST | Ten accepted cases met the sample minimum. Zero Setting A-positive cases fell below the GO threshold of six. The owner advanced the original calendar checkpoints. The gate evidence remains descriptive. |
| P5 Multi-project benchmark | In progress | Frozen-plan binding, single-case execution, pinned queues, baseline scoring and checkpoint replay work. Thirty new cases are accepted across all three projects. Continue toward 50, finalize the exclusion ledger and rerun the final metrics. |
| P6 Mutation and logistic ranker | Preparation in progress | The single-function synthetic pilot established feasibility. An isolated development checkout passed three focused tests and an offline logistic smoke test. The broader mutation corpus, frozen fold membership, leakage-checked real scoring, model comparisons and Holm adjustment are pending. |
| P7 Real-repository CLI | Complete | Two Black diffs ranked deterministically from the same pinned coverage revision. A clean WSL checkout reproduced the saved orders. A separate check rejected reuse of case-scoped Poetry coverage. |
| P8 Final report and reproducibility package | Pending | Produce final Markdown and JSON results and the complete manifest, save the environment pins and replay inputs, reproduce the headline outcomes from a clean clone and create the annotated study release tag. |
| P9 Advisory agent layer | Pending after P8 | Build the bounded LangGraph Change Analyst and Test Verifier with an offline stub, restricted tools and tests for the no-edit and no-merge-approval behavior. |

[Working plan](../MASTER-FULL.md) · [Phase log](PROGRESS.md) ·
[Black pilot](real-case-black-1493.md) · [Gate memo](gates/gate-memo.md) ·
[Frozen analysis plan](analysis-plan.md) · [Real CLI and synthetic pilot](gate-preparation.md)

## Prototype submission

The November 30 handoff archive was verified from a fresh extraction.
It contains the source, README, submission summary, Black reports and
pytest receipts, verification logs, lockfiles and the trusted offline
wheelhouse with checksums. The exact delivery revision is
`d4f655b40b60235264de4c71611113a842bf6210`. Its verifier ended in
`VERIFIED`, and toy demo run `54476ad9d94e4aa7bab36352f8bbcad7`
accepted 12 **TOY DATA** cases. The one **REAL DATA** Black pilot in
the ZIP is `black-1493-r2-20261129`.

The preserved `prototype-v0.1` tag resolves to
`4876990deef56cecac856a2d9e559cd4af1c2671`. The ZIP and its checksum
are available locally under
`.pytest_cache/mergelens-submission-2026-11-30/`. The ZIP SHA-256 is
`d98c69848e5b211e49261ff00f14155e232e0f2358e7a044fb7450c0a065333f`.
Delivery and the later study are tracked separately. Handoff remains local.
[Submission summary](SUBMISSION.md) · [Black pilot report](../reports/black-1493/REPORT.md)

## Setting B benchmark checkpoint

This snapshot contains one finalized archived execution per counted case.
Four early engineering runs and 15 superseded environment attempts
remain in the 49-attempt ledger. The 12 toy cases, Black #1493 and the
ten gate cases are outside these post-gate counts.

| Project | Pinned candidate entries | Accepted | Setting B positive cases | Setting A positive cases | Accepted suite scope |
| --- | ---: | ---: | ---: | ---: | --- |
| Black | 30 | 21 | 21 | 0 | Checkout pytest suite |
| Poetry | 4 | 2 | 2 | 0 | Checkout pytest suite |
| pandas | 43 | 7 | 7 | 0 | Publisher-pinned pytest modules |
| Total | 77 | 30 | 30 | 0 | 23 checkout, 7 module-scoped |

The first pandas run, `study-pandas-13509-r5-20261129`, passed all
13 tests on each fixed baseline. On the reversal,
`TestFloatIndexers::test_floating_tuples` failed and the other
12 passed. The accepted run bound the exact source revisions, Python
image, dependency lock, native extensions and frozen plan. pandas
#13695 also reproduced with separately compiled fixed and parent
extensions in run `study-pandas-13695-r5-20261129`.
[Pinned queues](../reports/post-gate-2026-11-29/queue.json) ·
[First pandas report and evidence](../reports/post-gate-2026-11-29/pandas-13509/REPORT.md) ·
[Attempt ledger](../reports/post-gate-2026-11-29/progress-checkpoint/attempts.json) ·
[Run statistics and IDs](../reports/post-gate-2026-11-29/progress-checkpoint/checkpoint.json)

### Descriptive baseline results

| Ranker | Mean Setting B APFD | 95% bootstrap interval |
| --- | ---: | ---: |
| Random | 0.623 | 0.572–0.675 |
| Changed-file | 0.661 | 0.580–0.736 |
| Coverage-based | 0.941 | 0.912–0.966 |

Coverage ranked highest on this sample. Setting A APFD is undefined
for all 30 cases because none had a positive label. Ranking overhead
was under the 10% target in all 21 Black and both Poetry cases.
None of the seven pandas cases met the target. Mean pandas ranking
overhead was 149% of the median fixed suite time for the scoped
tests. The complete checkpoint includes Recall@K, recall at the
time budget, time to first failure, missed-failure rate and the
descriptive paired baseline comparisons. The module-scoped pandas
results describe those modules. The final report needs to account
for the difference in scope, and learned-ranker comparisons have
yet to run.
[Full checkpoint metrics](../reports/post-gate-2026-11-29/progress-checkpoint/checkpoint.json) ·
[Analysis deviations](deviations.md)

## Work needed before the full release

1. **Complete P5 enrollment.** Take the next issues from the pinned
   numeric queues. Finish the later Poetry dependency closures and
   validate the remaining Black runtime variants and pandas native
   builds. Keep every failed attempt and its reason. Measure ranking
   overhead against the pandas module-scoped suites and report where
   the target is missed. Close P5 with the achieved sample size and
   the exact replayed per-project and pooled results.
2. **Finish P6.** Generate a module-stratified synthetic mutation
   corpus on source revisions outside the real evaluation cases.
   Retain mutants killed by stable tests and record survivors and
   invalid attempts. Freeze the leave-one-project-out and
   chronological memberships before fitting. Run the leakage
   verifier, train only on eligible synthetic rows and record any
   unscorable fold or negative result. Compare the learned ranker
   with all three baselines on the real held-out cases.
3. **Finish P8.** Build the final report and reproducibility package,
   including the full exclusion ledger, all timing and metric
   results, image and dependency pins, and one replay command per
   stage. Reproduce the headline numbers from a clean WSL clone.
4. **Finish P9.** Build and verify the advisory-only agent layer
   using the same library and sandboxed runner after P8.

The frozen P4 revision `e8c39a9714fbe970275db311683c3cd307ae2ea2`
returned `VERIFIED` in the full clean WSL verifier. At P5 revision
`ee80422e6bea5079250c4fa7f3f5ed074946d1dd`, the clean offline WSL
default selection returned 401 passed and 7 deselected. Checkpoint
replay matched the saved JSON byte for byte. The submission ZIP and
the 20 saved pandas #13509 evidence files passed their checksum
checks. The full P5 verifier and the study release replay remain
pending.
[Checkpoint validation](../reports/post-gate-2026-11-29/progress-checkpoint/validation.log)

## Replay this checkpoint on the current WSL workspace

```bash
cd /home/ayush_yadav/mergelens
mapfile -t archives < reports/post-gate-2026-11-29/progress-checkpoint/archives.txt
output="$(mktemp -d "$PWD/.pytest_cache/progress-replay-XXXXXX")/checkpoint.json"
.venv/bin/python -B -m mergelens.report.benchmark --output "$output" "${archives[@]}"
cmp reports/post-gate-2026-11-29/progress-checkpoint/checkpoint.json "$output"
```

The archive list points to the preserved local run directories. The
current project checkout and its local evidence support this replay.
P8 will package what a new machine needs to repeat it.
