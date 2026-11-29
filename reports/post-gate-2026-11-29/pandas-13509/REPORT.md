# REAL DATA staged case report

Project `pandas`, case `pandas-13509`, run `study-pandas-13509-r5-20261129`.
MergeLens commit `cdd4d89087130caf18650b8220b085a630771ec1`.
Dataset `PyBugHive` at `b62d56c19395c31eda9b9071ed6ad79cbf07f990`.
Fixed commit `e31f981d23c932c1679e7a893b01d7f6d936af5a` and buggy commit `042b6f00ad691345812e61bb7e86e52476805602`.
Image `sha256:2849edc5ba81f84b9275fe9fba1f8e3be1aa12c696780f7ea57d8c9de6d6ab6b`, Python `3.7.17`, lock SHA-256 `9d32bb80fc48b4a92a0b0023f41c5c64e0bb1ed5a3b495957ca05b5eed98e817`.
Outcome **accepted**.
Elapsed case time 28.729 s, sandbox time 21.560 s, and 1,290,034 logical artifact bytes.

Applied patch SHA-256 `289a4b31f5fb8a59b56ac4b4145b51121f9fb1843601078a24deedb4d5c9c75c`.

Suite scope includes these publisher-pinned test modules.

- `pandas/tests/indexing/test_floats.py`

Frozen analysis plan SHA-256 `7834ee1bf03067402f944e6825361e520dcb7875a694fc6d8a5307243b7be970`.

Ranking pipeline took 6.536 s (216.09% of the median fixed suite time).

## Setting A

0 positive labels across 0 tests.

Frozen cutoffs use K=0 and 0 seconds.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | n/a | n/a | n/a | n/a | n/a |
| changed-file | 1 | n/a | n/a | n/a | n/a | n/a |
| coverage-based | 1 | n/a | n/a | n/a | n/a | n/a |

## Setting B

1 positive labels across 13 tests.

Frozen cutoffs use K=2 and 0.01464564800262451141 seconds.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | 0.50031 | 0.15500 | 0.11700 | 0.07440 | 0.84500 |
| changed-file | 1 | 0.80769 | 0.00000 | 0.00000 | 0.03176 | 1.00000 |
| coverage-based | 1 | 0.80769 | 0.00000 | 0.00000 | 0.03176 | 1.00000 |

[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.
