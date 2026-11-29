# REAL DATA staged case report

Project `black`, case `black-55`, run `gate-black-55-20261129`.
MergeLens commit `9a669f1851aaa8845ee3b1f113393140529823ed`.
Dataset `PyBugHive` at `10.5281/zenodo.8339477`.
Fixed commit `92b377556e24616d5980a9010cf558da7fa35d28` and buggy commit `c7c8c4f5018844d69edbc961c922b29f0d6ceeaf`.
Image `sha256:cd8216af3466ab2b983af31500230a6f8c487d4122267e53e5da7b15c2bfd18a`, Python `3.7.17`, lock SHA-256 `2aa75f5ce2add8305cfe3bc53855ebf2682b960f5489371789de9cc4fd853660`.
Outcome **accepted**.
Elapsed case time 32.639 s, sandbox time 32.461 s, and 2,312,841 logical artifact bytes.

Applied patch SHA-256 `c866effd853a39d3fe5215a3b5114eb9ed23c0bfb89df9e2ed9b1c39d67ad31a`.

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
| random | 1000 | 0.49927 | 0.18600 | 0.00000 | 2.37568 | 0.81400 |
| changed-file | 1 | 0.56667 | 0.00000 | 0.00000 | 2.34035 | 1.00000 |
| coverage-based | 1 | 0.96667 | 1.00000 | 0.00000 | 0.21795 | 0.00000 |

[report.json](report.json) contains the saved ranking orders, reasons, labels and input hashes.
