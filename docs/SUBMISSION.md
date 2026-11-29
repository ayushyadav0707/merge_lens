# MergeLens prototype and Black pilot

This document records the prototype handoff. See the
[later project progress report](PROJECT-PROGRESS-2026-11-29.md)
for the completed gate and active research phases.

MergeLens ranks Python tests using stored fixed-revision evidence, explains
each ranking, and exports benchmark results. Rankings are advisory.
[Offline setup and demo](../README.md)

## Prototype verification and toy results

The preserved `prototype-v0.1` tag points to
`4876990deef56cecac856a2d9e559cd4af1c2671`. Its clean WSL verification
ended in `VERIFIED`. The release demo accepted **12 TOY DATA cases**,
produced byte-identical repeat rankings for the selected case, and exported
Markdown and JSON. The generated fixtures give coverage ranking a built-in
advantage. Recall@K, time-budget recall, time to first failure, and
missed-failure rate use provisional definitions.
[Original verification](STATUS.md#delivery-package) · [Toy results](TOY-RESULTS.md)

The submission ZIP pairs this summary with a delivery record containing
the exact packaged commit, its WSL verifier verdict, and its new toy demo run ID.

## One accepted real pilot

**Black #1493** was accepted in run `black-1493-r2-20261129` at
MergeLens commit `77921505ceba2d8b8b711108c625d3cddbdd5105`.
All three fixed baseline runs passed **143 tests each**.
The focused regression passed on the fixed checkout (pytest exit 0) and
failed as expected on the reversed checkout (pytest exit 1), where Black
returned the `src` directory instead of the common project root.
Setting A had eight eligible tests and **zero positive labels**. Its
scores are **undefined** for all rankers. Setting B had one positive
among 143 tests. This case establishes the regression reproduction and
provides a single Setting B ranking observation.
[Case notes](real-case-black-1493.md) · [Markdown report](../reports/black-1493/REPORT.md) · [JSON report](../reports/black-1493/report.json)

- Fixed checkout receipts [JUnit XML](../reports/black-1493/regression-fixed.xml) · [JSON](../reports/black-1493/regression-fixed.json)
- Reversed checkout receipts [JUnit XML](../reports/black-1493/regression-reversed.xml) · [JSON](../reports/black-1493/regression-reversed.json)

The upstream fixed revision is `2471b9256d9d9dfea1124d20072201693b9b0865`
and its buggy parent is `f90f50a7436ca13517933c290ef007e7cb2e7258`.
The pilot used Python 3.8.3, lock SHA-256
`c1019f7f2227c84f50fc3838a29251c85c0352ad65ecc5420ba7d17cdcedb7fd`,
and image `sha256:9d659d6c8f4face58a6efcf51f06d60f7e363278506f66129e530d8a2d0279fb`.
Report replay recomputes scores from saved evidence. A fresh Black test
run requires the pinned upstream snapshots, reversed patch and pilot
runtime image or its full build inputs.
[Case inputs and reproduction](real-case-black-1493.md#pinned-inputs)

## Remaining work

The 21-day gate started on 29 November 2026. The licensed two-project
sample, analysis-plan freeze, gate verdict, multi-project benchmark,
mutation and ML evaluation, two-diff real CLI evaluation, and agent layer
remain open. Before enrolling cases, record the applicable dataset terms
and pin the ordered case queues.
[Working brief](substitute-brief.md) · [Progress](PROGRESS.md)
