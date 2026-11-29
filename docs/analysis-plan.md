# MergeLens analysis plan draft

**Status** Draft for the day-12 freeze. Prepared on 29 November 2026 at
gate setup. The completed Black #1493 pilot informed procedure and
feasibility. Record the freeze date, plan digest, and deviations before
applying this plan to benchmark comparisons.

## Research question and hypotheses

Does fixed-revision evidence rank tests that reveal a reintroduced
regression earlier than the baselines? The primary outcome is case-level
single-fault APFD in Setting A. Compare the gated candidate, if one is
built, with random, changed-file, and coverage-based rankings. The null
hypothesis for each comparison is that paired case-level differences are
centered at zero. The expected direction is higher APFD for the candidate.
The gate reports the three baseline comparisons and coverage-baseline
headroom. Report Setting B separately as a secondary result. Synthetic
Setting M measures training yield and cost in a separate population.

## Case membership and labels

Enroll from pinned numeric-order project queues under the working brief.
Retain every attempt and its manifest disposition. An accepted case
requires an applied reverse patch, a stable test population and at least
one qualifying reversed failure in Setting B. Setting A takes the stable
tests unchanged from the actual buggy revision. Setting B takes all
stable fixed-revision tests. Save rank orders, seeds, inputs and hashes
before reading any reversed outcomes. Record zero-positive cases in
label-yield denominators. Their scores are undefined and omitted from
paired metric estimates. Report the count omitted by project and setting.

## Proposed metric definitions

For each stable test, use the fixed-revision duration observed during
coverage collection. Use that same duration across methods. Report the
full suite runtime and separate timing for ranking and coverage collection.

| Metric | Case-level definition |
| --- | --- |
| APFD | For \(n\) tests and the first positive at one-based rank \(r\), use \(1-r/n+1/(2n)\). |
| Recall@K | Count positives among the first \(K\) ranked tests and divide by all positives. Truncate the prefix at suite size when needed. |
| Recall at time budget | Accumulate fixed durations in rank order. Count positives whose test finishes at or before the budget and divide by all positives. |
| Time to first failure | Sum fixed durations through the first positive, including that test. Report in seconds. |
| Missed-failure rate | Divide positives outside the first \(K\) tests by all positives. This equals one minus Recall@K. |
| Ranking overhead | Divide elapsed ranking time by fixed full-suite elapsed time. Record coverage collection separately and compare ranking overhead with the PRD target of under 10%. |

For the freeze, propose a prefix of 10% of the setting's eligible tests
rounded up and a time budget of 10% of their total fixed test duration.
Relative cutoffs account for differences in suite size and runtime.
Keep the toy and historical pilot scores under their original
provisional cutoffs. An explicit benchmark replay is required to apply
the frozen cutoffs to an eligible archived run.

## Comparisons and reproducibility

- Average 1,000 saved random permutations within each case. Use seed 417
  for ranking, test ID for ties and seed 953 for bootstrap resampling.
- Report per-project and pooled case-level estimates, coverage-baseline
  headroom, and sample sizes. Bootstrap 10,000 times over cases for 95%
  percentile intervals, preserving case pairs for difference intervals.
  Use two-sided paired Wilcoxon signed-rank tests with midranks and zero
  differences omitted. Report effect sizes, paired counts, and all
  comparisons. Apply Holm adjustment to the three primary candidate
  comparisons if the gate retains the candidate.
- Keep ML training on synthetic cases drawn from earlier revisions and
  project groups disjoint from the real evaluation fold. Fix the splits
  before model fitting. Check that every feature is available at ranking
  time and that neither labels nor changed-state observations enter
  ranking inputs.
- At the day-12 freeze, record SHA-256 of this plan and bind the digest
  to subsequent study RunRecords. Document changes to endpoints,
  membership, cutoffs, exclusions, features, splits or statistics in a
  dated deviation record, with the reason and results already visible.
  Keep prior artifacts and analysis versions available for comparison.

[Working brief and gate criteria](substitute-brief.md) ·
[Technical design](MergeLens%20Technical%20Design%20Document.md) ·
[Workflow](MergeLens%20Workflow.md)
