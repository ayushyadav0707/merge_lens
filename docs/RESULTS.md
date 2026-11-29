# MergeLens study results

**51 accepted post-gate cases** under the frozen Setting B plan. The ledger contains 72 archived executions and 77 pinned queue entries.

## Setting B baseline results

| Project | Accepted | Random APFD | Changed-file APFD | Coverage APFD | Ranking overhead <10% |
| --- | ---: | ---: | ---: | ---: | ---: |
| black | 25 | 0.641 (0.584–0.699) | 0.675 (0.619–0.735) | 0.947 (0.915–0.973) | 26/26 measured |
| pandas | 23 | 0.534 (0.500–0.576) | 0.539 (0.428–0.646) | 0.953 (0.919–0.981) | 0/23 measured |
| poetry | 3 | 0.660 (0.502–0.798) | 0.990 (0.986–0.997) | 0.981 (0.966–0.999) | 3/3 measured |
| Pooled | 51 | 0.594 (0.558–0.633) | 0.632 (0.567–0.697) | 0.952 (0.930–0.970) | 29/52 measured |

Parentheses give seeded 95% case-bootstrap intervals. The replay JSON also records Recall@K, recall at the time budget, time to first failure, missed-failure rate, coverage headroom, and paired baseline comparisons.

Setting A had 0 cases with a positive test. APFD was undefined for 53 finalized case records.

Black and Poetry used checkout-wide test execution. pandas used the publisher-pinned pytest modules. The pooled values weight cases equally and include both scopes. Ranking overhead excludes coverage collection and includes finalized runs with a recorded ranking time. Mean measured pandas overhead was 135% of its scoped suite time.

## Mutation-trained logistic ranker

- black at `d3cc63316b10c3ddc0e6a97a71130f30598ba5ef` supplied synthetic cases from a separate source revision. The corpus recorded 8 killed, 8 surviving, and 0 invalid mutants.
- pandas at `185fcbebd8c65706a9e3fea2d1ae28aa2d8baa93` supplied synthetic cases from a separate source revision. The corpus recorded 11 killed, 8 surviving, and 1 invalid mutants.
- black scored 25 Setting B cases. The mean learned APFD and interval were 0.855 (0.768–0.928).
- pandas was unscorable because the project-and-time split yielded fewer than two eligible training classes.
- poetry scored 3 Setting B cases. The mean learned APFD and interval were 0.980 (0.966–0.999).

### Pooled paired Setting B comparisons

| Baseline | Mean learned-minus-baseline APFD (95% CI) | Paired cases | Holm-adjusted p |
| --- | ---: | ---: | ---: |
| random | 0.225 (0.121–0.315) | 28 | 0.0004582 |
| changed-file | 0.160 (0.063–0.248) | 28 | 0.003037 |
| coverage-based | -0.082 (-0.139–-0.033) | 28 | 0.01116 |

## Enrollment and scope

The queue ledger lists every pinned candidate, its selected run and setup diagnostics. Enrollment closed as soon as the archived total exceeded the target. Cases that finished after the cutoff remain outside the frozen cohort. The execution ledger retains superseded runs and exclusions. Only one finalized archive per issue contributes to the benchmark.

The study tests regressions reintroduced at pinned source revisions. The Setting B result applies to the fixed suites tested here, including regression tests introduced with the fixes. Model results apply to the scorable held-out folds above.

[Baseline metrics](../reports/post-gate-2026-11-29/enrollment/checkpoint.json) · [Learned ranker metrics](../reports/post-gate-2026-11-29/enrollment/learned.json) · [Execution ledger](../reports/post-gate-2026-11-29/enrollment/attempts.json) · [Queue ledger](../reports/post-gate-2026-11-29/enrollment/queue-ledger.json)
