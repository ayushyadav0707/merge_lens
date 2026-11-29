# REAL DATA staged case report

Project `black`, case `black-59`, run `gate-black-59-20261129`.
MergeLens commit `9a669f1851aaa8845ee3b1f113393140529823ed`.
Dataset `PyBugHive` at `10.5281/zenodo.8339477`.
Fixed commit `a970a205bcea73672e85468836b477d3262ee75e` and buggy commit `c9f8983936a3e4bf02ae4f71e9ccd0006baa5169`.
Image `sha256:cd8216af3466ab2b983af31500230a6f8c487d4122267e53e5da7b15c2bfd18a`, Python `3.7.17`, lock SHA-256 `2aa75f5ce2add8305cfe3bc53855ebf2682b960f5489371789de9cc4fd853660`.
Outcome **accepted**.
Elapsed case time 37.550 s, sandbox time 37.361 s, and 2,320,032 logical artifact bytes.

Applied patch SHA-256 `2c3f2dec768d20c2cbcb5176c2a09598056f787823b438c1702c932b7f9231a2`.

PROVISIONAL cutoffs use K=3 and 0.01 seconds.

## Setting A

0 positive labels across 13 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | n/a | n/a | n/a | n/a | n/a |
| changed-file | 1 | n/a | n/a | n/a | n/a | n/a |
| coverage-based | 1 | n/a | n/a | n/a | n/a | n/a |

## Setting B

1 positive labels across 15 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | 0.50227 | 0.20900 | 0.00000 | 2.74812 | 0.79100 |
| changed-file | 1 | 0.56667 | 0.00000 | 0.00000 | 2.62291 | 1.00000 |
| coverage-based | 1 | 0.83333 | 1.00000 | 0.00000 | 0.39858 | 0.00000 |

[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.
