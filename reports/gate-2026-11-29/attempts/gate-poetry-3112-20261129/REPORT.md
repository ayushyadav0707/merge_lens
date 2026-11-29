# REAL DATA staged case report

Project `poetry`, case `poetry-3112`, run `gate-poetry-3112-20261129`.
MergeLens commit `b91f777f2fe584deef99c9a4f03ca47bccea4332`.
Dataset `PyBugHive` at `10.5281/zenodo.8339477`.
Fixed commit `1188b31287df42de615d25b1642ec894c2bb0c12` and buggy commit `02307ba118ce96437b4ad50b8e376adb88a1901b`.
Image `sha256:d18af7aae4ca8607a049805504c2bca219cf0c810c3996c9669eaac0f2a1a04a`, Python `3.8.17`, lock SHA-256 `74c6c1b5a310402c31d7c4a55382d576e47393f6e5c35c7410b5abd9364d4cbe`.
Outcome **accepted**.
Elapsed case time 377.117 s, sandbox time 374.338 s, and 85,646,133 logical artifact bytes.

Applied patch SHA-256 `1a90fd82aae623c288c63f1b44f6f9fc0979272154c62ff61279cda170cf8e6c`.

PROVISIONAL cutoffs use K=3 and 0.01 seconds.

## Setting A

0 positive labels across 440 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | n/a | n/a | n/a | n/a | n/a |
| changed-file | 1 | n/a | n/a | n/a | n/a | n/a |
| coverage-based | 1 | n/a | n/a | n/a | n/a | n/a |

## Setting B

1 positive labels across 463 tests.

| Ranker | Samples | APFD | Recall@K | Time-budget recall | Time to first failure in s | Missed-failure rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1000 | 0.49653 | 0.00300 | 0.00000 | 20.82716 | 0.99700 |
| changed-file | 1 | 0.11339 | 0.00000 | 0.00000 | 40.10574 | 1.00000 |
| coverage-based | 1 | 0.99892 | 1.00000 | 0.00000 | 0.04817 | 0.00000 |

[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.
