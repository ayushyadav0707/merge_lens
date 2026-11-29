# REAL DATA staged case report

Project `poetry`, case `poetry-3115`, run `gate-poetry-3115-20261129`.
MergeLens commit `a985265b6dbc84d90840605c2d3a3ed76c7d03b1`.
Dataset `PyBugHive` at `10.5281/zenodo.8339477`.
Fixed commit `02307ba118ce96437b4ad50b8e376adb88a1901b` and buggy commit `9f7c9f8b15f8228cde459f143aea721dc835eb17`.
Image `sha256:d18af7aae4ca8607a049805504c2bca219cf0c810c3996c9669eaac0f2a1a04a`, Python `3.8.17`, lock SHA-256 `74c6c1b5a310402c31d7c4a55382d576e47393f6e5c35c7410b5abd9364d4cbe`.
Outcome **accepted**.
Elapsed case time 378.338 s, sandbox time 375.962 s, and 85,325,642 logical artifact bytes.

Applied patch SHA-256 `0c46de2b8e6533cc57648b9c73933869e96fda4dae5c6f76ebb0ec96fa0fd634`.

PROVISIONAL cutoffs use K=3 and 0.01 seconds.

## Setting A

0 positive labels across 440 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | n/a | n/a | n/a | n/a | n/a |
| changed-file | 1 | n/a | n/a | n/a | n/a | n/a |
| coverage-based | 1 | n/a | n/a | n/a | n/a | n/a |

## Setting B

1 positive labels across 461 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | 0.49364 | 0.00700 | 0.00000 | 21.11489 | 0.99300 |
| changed-file | 1 | 0.11171 | 0.00000 | 0.00000 | 40.36674 | 1.00000 |
| coverage-based | 1 | 0.99892 | 1.00000 | 0.00000 | 0.03921 | 0.00000 |

[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.
