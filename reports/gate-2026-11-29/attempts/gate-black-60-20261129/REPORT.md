# REAL DATA staged case report

Project `black`, case `black-60`, run `gate-black-60-20261129`.
MergeLens commit `9a669f1851aaa8845ee3b1f113393140529823ed`.
Dataset `PyBugHive` at `10.5281/zenodo.8339477`.
Fixed commit `cf6f577928f5a1f4e98b02b8e723311cae830305` and buggy commit `7bd6f3cb2ff11d385dbe433e2b03e9f7c94be33e`.
Image `sha256:cd8216af3466ab2b983af31500230a6f8c487d4122267e53e5da7b15c2bfd18a`, Python `3.7.17`, lock SHA-256 `2aa75f5ce2add8305cfe3bc53855ebf2682b960f5489371789de9cc4fd853660`.
Outcome **accepted**.
Elapsed case time 29.116 s, sandbox time 28.966 s, and 2,371,096 logical artifact bytes.

Applied patch SHA-256 `76c992eba4936d6e066d93cf93b8c28825e9a34e35df4a1e9a1f9fec9474d1ff`.

PROVISIONAL cutoffs use K=3 and 0.01 seconds.

## Setting A

0 positive labels across 14 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | n/a | n/a | n/a | n/a | n/a |
| changed-file | 1 | n/a | n/a | n/a | n/a | n/a |
| coverage-based | 1 | n/a | n/a | n/a | n/a | n/a |

## Setting B

1 positive labels across 16 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | 0.51219 | 0.19500 | 0.00000 | 2.02607 | 0.80500 |
| changed-file | 1 | 0.46875 | 0.00000 | 0.00000 | 2.24275 | 1.00000 |
| coverage-based | 1 | 0.96875 | 1.00000 | 0.00000 | 0.05929 | 0.00000 |

[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.
