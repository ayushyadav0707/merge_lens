# REAL DATA staged case report

Project `black`, case `black-95`, run `gate-black-95-20261129`.
MergeLens commit `b91f777f2fe584deef99c9a4f03ca47bccea4332`.
Dataset `PyBugHive` at `10.5281/zenodo.8339477`.
Fixed commit `2f260514f67f154d1c8f59bc9ea899406d8a2cfd` and buggy commit `4787294622f9053525fb2373db207dd4a35520dc`.
Image `sha256:cd8216af3466ab2b983af31500230a6f8c487d4122267e53e5da7b15c2bfd18a`, Python `3.7.17`, lock SHA-256 `2aa75f5ce2add8305cfe3bc53855ebf2682b960f5489371789de9cc4fd853660`.
Outcome **accepted**.
Elapsed case time 37.358 s, sandbox time 36.990 s, and 3,739,280 logical artifact bytes.

Applied patch SHA-256 `7319b03ce8ae1adfc979cc0bba50a482a138c09012750ee228230a3747f1ac01`.

PROVISIONAL cutoffs use K=3 and 0.01 seconds.

## Setting A

0 positive labels across 26 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | n/a | n/a | n/a | n/a | n/a |
| changed-file | 1 | n/a | n/a | n/a | n/a | n/a |
| coverage-based | 1 | n/a | n/a | n/a | n/a | n/a |

## Setting B

1 positive labels across 27 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | 0.47485 | 0.09200 | 0.00000 | 3.51839 | 0.90800 |
| changed-file | 1 | 0.46296 | 0.00000 | 0.00000 | 3.95622 | 1.00000 |
| coverage-based | 1 | 0.98148 | 1.00000 | 0.00000 | 0.05393 | 0.00000 |

[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.
