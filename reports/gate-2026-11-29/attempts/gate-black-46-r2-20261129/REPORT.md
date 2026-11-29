# REAL DATA staged case report

Project `black`, case `black-46`, run `gate-black-46-r2-20261129`.
MergeLens commit `9a669f1851aaa8845ee3b1f113393140529823ed`.
Dataset `PyBugHive` at `10.5281/zenodo.8339477`.
Fixed commit `df7aacb43eb16f91adcb558905625d75ee804753` and buggy commit `92b377556e24616d5980a9010cf558da7fa35d28`.
Image `sha256:cd8216af3466ab2b983af31500230a6f8c487d4122267e53e5da7b15c2bfd18a`, Python `3.7.17`, lock SHA-256 `2aa75f5ce2add8305cfe3bc53855ebf2682b960f5489371789de9cc4fd853660`.
Outcome **accepted**.
Elapsed case time 30.018 s, sandbox time 29.797 s, and 2,313,776 logical artifact bytes.

Applied patch SHA-256 `8d590ad2ac6293a94568a3d85ab85914f1a3d247895846728f73be609dedfe70`.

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
| random | 1000 | 0.50507 | 0.21600 | 0.00000 | 2.11532 | 0.78400 |
| changed-file | 1 | 0.56667 | 0.00000 | 0.00000 | 2.08598 | 1.00000 |
| coverage-based | 1 | 0.96667 | 1.00000 | 0.00000 | 0.21271 | 0.00000 |

[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.
