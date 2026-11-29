# REAL DATA staged case report

Project `poetry`, case `poetry-3098`, run `gate-poetry-3098-20261129`.
MergeLens commit `b91f777f2fe584deef99c9a4f03ca47bccea4332`.
Dataset `PyBugHive` at `10.5281/zenodo.8339477`.
Fixed commit `746d741d81f7b2dd39798ac95e867052d8a4d9d0` and buggy commit `08ab6ca43d4de4aa3e4df4d46fb027dc46c1fcea`.
Image `sha256:d18af7aae4ca8607a049805504c2bca219cf0c810c3996c9669eaac0f2a1a04a`, Python `3.8.17`, lock SHA-256 `74c6c1b5a310402c31d7c4a55382d576e47393f6e5c35c7410b5abd9364d4cbe`.
Outcome **accepted**.
Elapsed case time 360.976 s, sandbox time 358.599 s, and 69,501,550 logical artifact bytes.

Applied patch SHA-256 `a50a182ea2f6e6d8457fdc67b41ad79de9aa17cae9dc773825c65c8d3450963b`.

PROVISIONAL cutoffs use K=3 and 0.01 seconds.

## Setting A

0 positive labels across 268 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | n/a | n/a | n/a | n/a | n/a |
| changed-file | 1 | n/a | n/a | n/a | n/a | n/a |
| coverage-based | 1 | n/a | n/a | n/a | n/a | n/a |

## Setting B

3 positive labels across 459 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | 0.74668 | 0.00533 | 0.00000 | 10.78331 | 0.99467 |
| changed-file | 1 | 0.75926 | 0.00000 | 0.00000 | 21.52272 | 1.00000 |
| coverage-based | 1 | 0.99237 | 0.00000 | 0.00000 | 0.26088 | 1.00000 |

[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.
