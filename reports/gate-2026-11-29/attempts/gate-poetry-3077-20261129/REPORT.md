# REAL DATA staged case report

Project `poetry`, case `poetry-3077`, run `gate-poetry-3077-20261129`.
MergeLens commit `b91f777f2fe584deef99c9a4f03ca47bccea4332`.
Dataset `PyBugHive` at `10.5281/zenodo.8339477`.
Fixed commit `68f2cc7032d738981a4af52fdff159df95e55a12` and buggy commit `5d0c7965a9c1afacd96faeacf722ae361983af36`.
Image `sha256:d18af7aae4ca8607a049805504c2bca219cf0c810c3996c9669eaac0f2a1a04a`, Python `3.8.17`, lock SHA-256 `74c6c1b5a310402c31d7c4a55382d576e47393f6e5c35c7410b5abd9364d4cbe`.
Outcome **excluded**.
Elapsed case time 391.692 s, sandbox time 389.527 s, and 90,220,401 logical artifact bytes.

Exclusion **no failing test**. none of the stable tests failed on reversed source

Applied patch SHA-256 `f73bcf3b8a4ad12ec6dc980c6006b5ff58af182e62f927f238c685ffef2f5d90`.

PROVISIONAL cutoffs use K=3 and 0.01 seconds.

## Setting A

0 positive labels across 475 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | n/a | n/a | n/a | n/a | n/a |
| changed-file | 1 | n/a | n/a | n/a | n/a | n/a |
| coverage-based | 1 | n/a | n/a | n/a | n/a | n/a |

## Setting B

0 positive labels across 475 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | n/a | n/a | n/a | n/a | n/a |
| changed-file | 1 | n/a | n/a | n/a | n/a | n/a |
| coverage-based | 1 | n/a | n/a | n/a | n/a | n/a |

[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.
