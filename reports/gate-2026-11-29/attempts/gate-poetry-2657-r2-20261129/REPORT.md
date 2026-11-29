# REAL DATA staged case report

Project `poetry`, case `poetry-2657`, run `gate-poetry-2657-r2-20261129`.
MergeLens commit `b91f777f2fe584deef99c9a4f03ca47bccea4332`.
Dataset `PyBugHive` at `10.5281/zenodo.8339477`.
Fixed commit `c264bc0ffd26cfcf9a4610dc7cd5f07e1f7a0401` and buggy commit `d5a99f004cc3f6b2e82f9b40949f4d24ca4eb3e3`.
Image `sha256:1c0be0fb50190ffb7e9d478d46d7a2d176639334db1709dfeba9884ca6ea47d1`, Python `3.8.17`, lock SHA-256 `f4ff5130096282aafd988601639de7806a290a54ab33e4b7a1d2deebcd7fa8ee`.
Outcome **accepted**.
Elapsed case time 223.921 s, sandbox time 221.165 s, and 73,872,163 logical artifact bytes.

Applied patch SHA-256 `62878e9526737bd6e53e95df01490f0d8339f96f02f5669717b6259511d450f4`.

PROVISIONAL cutoffs use K=3 and 0.01 seconds.

## Setting A

0 positive labels across 396 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | n/a | n/a | n/a | n/a | n/a |
| changed-file | 1 | n/a | n/a | n/a | n/a | n/a |
| coverage-based | 1 | n/a | n/a | n/a | n/a | n/a |

## Setting B

1 positive labels across 398 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | 0.50897 | 0.00900 | 0.00000 | 14.43851 | 0.99100 |
| changed-file | 1 | 0.66457 | 0.00000 | 0.00000 | 9.08761 | 1.00000 |
| coverage-based | 1 | 0.99623 | 1.00000 | 0.00000 | 0.71837 | 0.00000 |

[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.
