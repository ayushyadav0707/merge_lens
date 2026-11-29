# Black #1493 real-case pilot

**Date:** 29 November 2026  
**Run:** `black-1493-r2-20261129`  
**Outcome:** accepted  
**MergeLens revision:** `77921505ceba2d8b8b711108c625d3cddbdd5105`

## Pinned inputs

- Discovery source: PyBugHive's Black #1493 case example. The tested
  source trees are the upstream Black Git revisions below; both carry
  the same MIT license.
- Fixed commit: `2471b9256d9d9dfea1124d20072201693b9b0865`.
- Buggy commit: `f90f50a7436ca13517933c290ef007e7cb2e7258` (the fixed
  commit's first parent).
- Reversed patch SHA-256:
  `7aa95321c7f5834d6185f53055a15c2ab4593c9da28a97bfa62a3eb040b5f3b9`.
- Python: `3.8.3`; 28 locked packages; lock SHA-256:
  `c1019f7f2227c84f50fc3838a29251c85c0352ad65ecc5420ba7d17cdcedb7fd`.
- Offline image: `sha256:9d659d6c8f4face58a6efcf51f06d60f7e363278506f66129e530d8a2d0279fb`.
- Regression node:
  `tests/test_black.py::BlackTestCase::test_find_project_root`.

The exact pytest collection had 143 test nodes, including the target.
The source-only reverse patch reproduced the pinned buggy source while
preserving the fixed `tests/test_black.py` module for Setting B.

## Regression test result

The target was rerun through `SandboxRunner` in the same offline image.
Pytest's terminal plugin was disabled for this focused check because the
old pinned `wcwidth` terminal summary imports `pkg_resources`; JUnit XML
and the sandbox exit code recorded the test result directly.

| Checkout | Pytest result | Exit code | Evidence |
| --- | --- | ---: | --- |
| Fixed Black commit | 1 test passed | 0 | [`regression-fixed.xml`](../reports/black-1493/regression-fixed.xml) · [JSON receipt](../reports/black-1493/regression-fixed.json) |
| Reversed source at buggy commit | 1 test failed as expected | 1 | [`regression-reversed.xml`](../reports/black-1493/regression-reversed.xml) · [JSON receipt](../reports/black-1493/regression-reversed.json) |

The reversed failure is the regression assertion: Black chose the `src`
directory instead of the common project root. The clean JUnit receipt
contains one failed test and no pytest infrastructure error.

## Staged run and scores

The accepted staged run completed three fixed baseline executions. Each
passed all 143 tests; there were zero flaky tests and zero baseline
failures. The changed-outcome label was positive for the regression node
in Setting B. Setting A contained 8 eligible tests and no positive labels;
its metric values are therefore undefined. Setting B contained 143 tests
and one positive label.

The report uses the still-provisional `K=3` and `0.01 s` time budget.
Values below are Setting B only; they are a one-case result and do not
establish general ranking performance.

| Ranker | APFD | Recall@3 | Recall at 0.01 s | Time to first failure (s) | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: |
| Random (1,000 orders) | 0.50248 | 0.019 | 0.011 | 15.50437 | 0.981 |
| Changed-file | 0.63287 | 0 | 0 | 14.95302 | 1 |
| Coverage-based | 0.99650 | 1 | 1 | 0.00121 | 0 |

The coverage result is near-perfect for this single positive test. Since
the primary Setting A has no positive labels, this pilot provides no
Setting A APFD comparison and is not a gate verdict.

Measured case elapsed time was 97.292 seconds, sandbox time was 96.224
seconds, and logical saved artifacts totaled 14,991,847 bytes. The
measurements exclude dependency acquisition and image-build storage.

## Saved report and source evidence

- [Markdown report](../reports/black-1493/REPORT.md)
- [JSON report with orders, reasons, labels and input hashes](../reports/black-1493/report.json)
- Full ignored staged archive: `.pytest_cache/black-1493-pilot-6h6u8p5n/attempt-v1.2/`
- Original generated report: `.pytest_cache/black-1493-pilot-6h6u8p5n/report-v1.2/`

The earlier aborted environment and artifact-transfer attempts remain in
the ignored evidence directory for audit. They are not used in this
accepted report.
