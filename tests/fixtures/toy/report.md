# TOY DATA benchmark

Run ID `99999999999999999999999999999999`.
Source benchmark run ID `11111111111111111111111111111111`.
MergeLens commit `aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa`. Image ID `sha256:dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd`.
The MergeLens source tree was clean at the start of the run.
Generated 2 cases and accepted 1.
Recall cut-off K was 3 and the time budget was 0.01 seconds.
Random uses the mean across 1,000 saved permutations per case and setting.
Each interval uses 10,000 case-level resamples. The four metrics marked PROVISIONAL use the toy definitions in STATUS.md.

## TOY DATA case commits and exclusions

Base is the fixed revision used for coverage. Head identifies the buggy revision targeted by the reverse patch.

| Case | Base (fixed commit) | Head (buggy commit) | Setting A positives | Setting B positives | Exclusion |
| --- | --- | --- | ---: | ---: | --- |
| toy-01 | `bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb` | `cccccccccccccccccccccccccccccccccccccccc` | 1 | 1 |  |
| toy-02 | `eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee` | `ffffffffffffffffffffffffffffffffffffffff` | n/a | n/a | timeout |

## Setting A

This setting uses stable, unchanged tests. Values are case means with 95% bootstrap intervals.
Cases with zero positives and undefined metrics: 0.

### TOY DATA metrics for Setting A

| Ranker | Cases scored | APFD | Recall@K (PROVISIONAL) | Time-budget recall (PROVISIONAL) | Time to first failure in s (PROVISIONAL) | Missed-failure rate (PROVISIONAL) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1 | 0.75000 [0.75000, 0.75000] | 1.00000 [1.00000, 1.00000] | 1.00000 [1.00000, 1.00000] | 0.00300 [0.00300, 0.00300] | 0.00000 [0.00000, 0.00000] |
| changed-file | 1 | 0.75000 [0.75000, 0.75000] | 1.00000 [1.00000, 1.00000] | 1.00000 [1.00000, 1.00000] | 0.00300 [0.00300, 0.00300] | 0.00000 [0.00000, 0.00000] |
| coverage-based | 1 | 0.75000 [0.75000, 0.75000] | 1.00000 [1.00000, 1.00000] | 1.00000 [1.00000, 1.00000] | 0.00300 [0.00300, 0.00300] | 0.00000 [0.00000, 0.00000] |

### TOY DATA paired APFD comparisons for Setting A

| Methods | Cases paired | Wilcoxon W | Two-sided p |
| --- | ---: | ---: | ---: |
| random / changed-file | 1 | 0 | 1.00000 |
| random / coverage-based | 1 | 0 | 1.00000 |
| changed-file / coverage-based | 1 | 0 | 1.00000 |

## Setting B

This setting uses all stable tests. Values are case means with 95% bootstrap intervals.
Cases with zero positives and undefined metrics: 0.

### TOY DATA metrics for Setting B

| Ranker | Cases scored | APFD | Recall@K (PROVISIONAL) | Time-budget recall (PROVISIONAL) | Time to first failure in s (PROVISIONAL) | Missed-failure rate (PROVISIONAL) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| random | 1 | 0.75000 [0.75000, 0.75000] | 1.00000 [1.00000, 1.00000] | 1.00000 [1.00000, 1.00000] | 0.00300 [0.00300, 0.00300] | 0.00000 [0.00000, 0.00000] |
| changed-file | 1 | 0.75000 [0.75000, 0.75000] | 1.00000 [1.00000, 1.00000] | 1.00000 [1.00000, 1.00000] | 0.00300 [0.00300, 0.00300] | 0.00000 [0.00000, 0.00000] |
| coverage-based | 1 | 0.75000 [0.75000, 0.75000] | 1.00000 [1.00000, 1.00000] | 1.00000 [1.00000, 1.00000] | 0.00300 [0.00300, 0.00300] | 0.00000 [0.00000, 0.00000] |

### TOY DATA paired APFD comparisons for Setting B

| Methods | Cases paired | Wilcoxon W | Two-sided p |
| --- | ---: | ---: | ---: |
| random / changed-file | 1 | 0 | 1.00000 |
| random / coverage-based | 1 | 0 | 1.00000 |
| changed-file / coverage-based | 1 | 0 | 1.00000 |

## TOY DATA limitations

- The cases come from a deterministic toy generator.
- The intervals and p-values describe these toy cases and timings.
- The analysis plan remains unfrozen.
- Timing-based metrics and coverage-ranking duration tie-breaks can vary across machines and repetitions.
