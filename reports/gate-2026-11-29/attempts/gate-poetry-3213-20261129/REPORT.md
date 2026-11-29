# REAL DATA staged case report

Project `poetry`, case `poetry-3213`, run `gate-poetry-3213-20261129`.
MergeLens commit `a985265b6dbc84d90840605c2d3a3ed76c7d03b1`.
Dataset `PyBugHive` at `10.5281/zenodo.8339477`.
Fixed commit `e878a5d4e7aeaf022201a55254d5878d1972b63c` and buggy commit `89e1d7c11c7566e5735173e17a041a4894f870a4`.
Image `sha256:d18af7aae4ca8607a049805504c2bca219cf0c810c3996c9669eaac0f2a1a04a`, Python `3.8.17`, lock SHA-256 `74c6c1b5a310402c31d7c4a55382d576e47393f6e5c35c7410b5abd9364d4cbe`.
Outcome **accepted**.
Elapsed case time 385.067 s, sandbox time 382.602 s, and 89,216,204 logical artifact bytes.

Applied patch SHA-256 `28b5a0dcbc27788f8753f98fe004959a0bd2f51ad76533d664749181a279e8fe`.

PROVISIONAL cutoffs use K=3 and 0.01 seconds.

## Setting A

0 positive labels across 450 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | n/a | n/a | n/a | n/a | n/a |
| changed-file | 1 | n/a | n/a | n/a | n/a | n/a |
| coverage-based | 1 | n/a | n/a | n/a | n/a | n/a |

## Setting B

1 positive labels across 479 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | 0.50847 | 0.00600 | 0.00000 | 22.39554 | 0.99400 |
| changed-file | 1 | 0.12422 | 0.00000 | 0.00000 | 43.90837 | 1.00000 |
| coverage-based | 1 | 0.99687 | 1.00000 | 0.00000 | 0.08175 | 0.00000 |

[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.
