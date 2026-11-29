# MergeLens analysis deviations

## 29 November 2026 IST

- **Calendar.** The owner asked to freeze the plan and make the gate
  decision once all ten accepted cases were available. This advances
  the original 10 December and 19 December checkpoints. The sample,
  case order, exclusions and six-case GO threshold stand as recorded.
- **Primary setting.** The pre-gate draft at Git revision `720c19d`
  proposed Setting A APFD. The completed gate showed zero Setting A
  positives and a Setting B positive in all ten cases. Under ADJUST,
  Setting B APFD becomes primary for newly enrolled cases. Setting A
  yield and defined scores remain secondary. This changes the scope
  to stable tests available in the fixed suite, including changed or
  newly added tests.
- **Evidence visible at freeze.** The ten cases, their exclusions,
  label yields, all three baseline scores and the Black synthetic
  feasibility pilot were already available. The B coverage baseline
  mean APFD was 0.970. Gate and pilot results remain descriptive.
  No confirmatory comparisons have been evaluated under the frozen plan.

- **Coverage tie break.** The first post-gate executions used the historical
  duration tie break for equal coverage scores. Preserve these archives as
  engineering evidence under their original run IDs. Replay now checks the
  frozen test-ID rule. Retries reuse the same case definitions and publish
  under new run IDs. Preliminary results do not guide enrollment or analysis.

[Gate memo](gates/gate-memo.md) · [Frozen plan](analysis-plan.md)
