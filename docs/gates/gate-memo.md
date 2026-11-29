# MergeLens gate decision

**ADJUST on 29 November 2026 IST.** The owner advanced the closing
checkpoint after evidence collection finished. The sample reached
ten reproduced cases across two projects. Setup blockers were
encountered and recorded, and both projects completed the required
reproduction sample. The STOP or SWITCH condition does not apply.
Zero accepted cases had a Setting A positive, below the six needed
for GO. Under the working rule, the verdict is ADJUST.
[Working brief](../substitute-brief.md#day-21-gate) · [Deviation record](../deviations.md)

## Case flow and label yield

| Project | Distinct case IDs attempted | Accepted and reproduced | Excluded case IDs | Setting A-positive accepted cases | Setting B-positive accepted cases |
| --- | ---: | ---: | --- | ---: | ---: |
| Black | 7 | 5 | #74 and #80, unsupported absolute documentation links | 0/5 | 5/5 |
| Poetry | 7 | 5 | #3077, no qualifying reversed failure. #3079, reversed test collection failed | 0/5 | 5/5 |

The ledger contains 15 completed attempt records and one separate
coverage-export abort. A failed Black #46 collection and the Poetry
#2657 export abort preceded successful retries under distinct run IDs.
Zero of the 14 distinct attempted cases ended with an `install failed`
disposition. A Poetry source-wheel build failed during preparation and
was recovered. The ledger and setup logs measure different denominators,
so a dependency installation-attempt failure rate cannot be computed.
[Attempt ledger](../../reports/gate-2026-11-29/attempts.json) · [Attempt notes](../gate-runs.md)

| Accepted issue | Run ID | Case elapsed (s) | Logical saved bytes |
| --- | --- | ---: | ---: |
| Black #46 | `gate-black-46-r2-20261129` | 30.02 | 2,313,776 |
| Black #55 | `gate-black-55-20261129` | 32.64 | 2,312,841 |
| Black #59 | `gate-black-59-20261129` | 37.55 | 2,320,032 |
| Black #60 | `gate-black-60-20261129` | 29.12 | 2,371,096 |
| Black #95 | `gate-black-95-20261129` | 37.36 | 3,739,280 |
| Poetry #2657 | `gate-poetry-2657-r2-20261129` | 223.92 | 73,872,163 |
| Poetry #3098 | `gate-poetry-3098-20261129` | 360.98 | 69,501,550 |
| Poetry #3112 | `gate-poetry-3112-20261129` | 377.12 | 85,646,133 |
| Poetry #3115 | `gate-poetry-3115-20261129` | 378.34 | 85,325,642 |
| Poetry #3213 | `gate-poetry-3213-20261129` | 385.07 | 89,216,204 |

Elapsed time and bytes describe observed case execution and artifacts.
They exclude dependency acquisition and image-build storage. The
ledger records timings and artifact sizes for excluded attempts as
well. Median fixed coverage collection was 8.05 seconds for Black
and 101.40 seconds for Poetry, with different context export scopes.
[Per-run costs](../../reports/gate-2026-11-29/attempts.json)

## Baseline performance

Setting A scores are undefined. In Setting B, the pooled mean APFD was
0.525 for random, 0.440 for changed-file, and 0.970 for coverage-based
ranking. The coverage baseline's 95% case-bootstrap interval was
0.937–0.991. Its mean APFD was 0.943 for Black and 0.997 for Poetry.
[APFD estimates and intervals](../../reports/gate-2026-11-29/preliminary-summary.json)

The pooled Setting B recall curve uses the ceiling of each fraction of
eligible tests. Cells give the case mean and 95% percentile intervals
from 10,000 case resamples. Random orders are averaged within each case.

| Ranker | First 10% | First 25% | First 50% |
| --- | ---: | ---: | ---: |
| Random | 0.116 [0.104, 0.127] | 0.255 [0.244, 0.265] | 0.512 [0.499, 0.526] |
| Changed-file | 0.000 [0.000, 0.000] | 0.033 [0.000, 0.100] | 0.467 [0.167, 0.767] |
| Coverage-based | 0.900 [0.700, 1.000] | 1.000 [1.000, 1.000] | 1.000 [1.000, 1.000] |

Coverage ranking found all Setting B positives within the first
quarter of eligible tests in this gate sample. The broader study
will estimate the candidate's difference from coverage and report
ranking overhead separately. Gate performance is descriptive.
[Complete pooled and project curves](../../reports/gate-2026-11-29/gate-recall-curves.json)

Recompute the curves from the local run archives in WSL.

```bash
cd /home/ayush_yadav/mergelens
replay=$(mktemp -d "$PWD/.pytest_cache/gate-curves-XXXXXX")
PYTHONPATH=. .venv/bin/python -B reports/gate-2026-11-29/recompute-gate-curves.py "$replay/curves.json"
cmp "$replay/curves.json" reports/gate-2026-11-29/gate-recall-curves.json
```

## Authorized study scope

Proceed under the frozen plan with Setting B APFD as primary on newly
enrolled real cases. Keep Setting A yield and defined scores as
secondary outcomes. Keep gate cases out of confirmatory analysis and
retain their original scores. The synthetic feasibility pilot produced
five kills in one Black Primer function and supplies no evidence of
general ranker superiority. The full mutation and ML studies remain
conditional on the frozen plan's eligibility and leakage checks.
[Frozen analysis plan](../analysis-plan.md) · [Synthetic pilot](../gate-preparation.md#synthetic-mutation-feasibility-pilot)
