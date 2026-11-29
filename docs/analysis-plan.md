# MergeLens frozen analysis plan

**Status** Frozen on 29 November 2026 IST for the post-gate study.
The owner advanced the calendar checkpoints after the gate sample
completed. This plan uses the gate's ADJUST decision. The earlier draft
and results already visible at freeze are recorded in the deviation log.
[Plan checksum](analysis-plan.sha256) · [Gate decision](gates/gate-memo.md) · [Deviation log](deviations.md)

## Research question and hypotheses

Can a ranker using fixed-revision evidence detect reintroduced regressions
earlier when the fixed suite's stable regression tests are available?
The primary outcome is case-level single-fault APFD in **Setting B**.
Compare the candidate, if an eligible model can be trained, with random,
changed-file, and coverage-based rankings. The null hypothesis for each
comparison is that paired case-level differences are centered at zero.
The expected direction is higher APFD for the candidate. Give the
coverage comparison particular attention because the gate showed little
headroom. Report Setting A yield and secondary scores where defined.
Setting M supplies synthetic training and feasibility evidence.

## Case membership and labels

Enroll from pinned numeric-order project queues under the working brief.
Use newly enrolled real cases for confirmatory evaluation. Exclude the
ten gate cases and Black #1493 from confirmatory estimates, model
training, feature selection and threshold calibration. Preserve them
as descriptive feasibility evidence.
Retain every attempt and its manifest disposition. An accepted case
requires an applied reverse patch, a stable test population and at least
one qualifying reversed failure in Setting B. Setting A takes the stable
tests unchanged from the actual buggy revision. Setting B takes all
stable fixed-revision tests. Save rank orders, seeds, inputs and hashes
before reading any reversed outcomes. Record zero-positive cases in
label-yield denominators. Their scores are undefined and omitted from
paired metric estimates. Report the count omitted by project and setting.

## Metric definitions and cutoffs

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

Set the prefix to `ceil(n/10)` tests and the time budget to one tenth
of the sum of eligible fixed test durations, per case and setting.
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
  differences omitted. Report mean paired differences with intervals,
  paired counts, and all
  comparisons. Apply Holm adjustment to the three primary candidate
  comparisons if the gate retains the candidate.
- Hold out one project per evaluation fold. Train on synthetic cases
  from other projects with source revisions preceding the earliest
  real fixed-commit timestamp in that fold. Pin these memberships
  before fitting. Report folds lacking a usable split or both training
  classes as unscorable. Check that ranking inputs contain only
  fixed-state information and run the leakage verifier before reporting.
- Verify the SHA-256 in `docs/analysis-plan.sha256` before the next
  study run and set it as `plan_hash` in each post-freeze RunRecord.
  Historical gate records retain their original null digest and
  provisional cutoffs. The historical pilot driver must gain a
  plan-binding entry point before use for post-freeze study runs.
  Document changes to endpoints,
  membership, cutoffs, exclusions, features, splits or statistics in a
  dated deviation record, with the reason and results already visible.
  Keep prior artifacts and analysis versions available for comparison.

[Working brief and gate criteria](substitute-brief.md) ·
[Technical design](MergeLens%20Technical%20Design%20Document.md) ·
[Workflow](MergeLens%20Workflow.md)
