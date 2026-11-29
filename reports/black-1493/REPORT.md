# REAL DATA staged case report

Project `black`, case `black-1493`, run `black-1493-r2-20261129`.
MergeLens commit `77921505ceba2d8b8b711108c625d3cddbdd5105`.
Dataset `PyBugHive` at `psf/black@2471b9256d9d9dfea1124d20072201693b9b0865`.
Fixed commit `2471b9256d9d9dfea1124d20072201693b9b0865` and buggy commit `f90f50a7436ca13517933c290ef007e7cb2e7258`.
Image `sha256:9d659d6c8f4face58a6efcf51f06d60f7e363278506f66129e530d8a2d0279fb`, Python `3.8.3`, lock SHA-256 `c1019f7f2227c84f50fc3838a29251c85c0352ad65ecc5420ba7d17cdcedb7fd`.
Outcome **accepted**.
Elapsed case time 97.292 s, sandbox time 96.224 s, and 14,991,847 logical artifact bytes.

Applied patch SHA-256 `7aa95321c7f5834d6185f53055a15c2ab4593c9da28a97bfa62a3eb040b5f3b9`.

PROVISIONAL cutoffs use K=3 and 0.01 seconds.

## Setting A

0 positive labels across 8 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | n/a | n/a | n/a | n/a | n/a |
| changed-file | 1 | n/a | n/a | n/a | n/a | n/a |
| coverage-based | 1 | n/a | n/a | n/a | n/a | n/a |

## Setting B

1 positive labels across 143 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | 0.50248 | 0.01900 | 0.01100 | 15.50437 | 0.98100 |
| changed-file | 1 | 0.63287 | 0.00000 | 0.00000 | 14.95302 | 1.00000 |
| coverage-based | 1 | 0.99650 | 1.00000 | 1.00000 | 0.00121 | 0.00000 |

[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.
