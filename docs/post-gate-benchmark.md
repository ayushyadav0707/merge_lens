# Post-gate benchmark

Use the frozen Setting B study design for newly enrolled issues from the
versioned inventory. The single-case command checks out-of-cohort
commit pairs, binds the verified plan bytes to the RunRecord, stores
rankings before reversed observations, and exports the archived report.
[Frozen plan](analysis-plan.md) · [Gate verdict](gates/gate-memo.md)

```bash
cd /home/ayush_yadav/mergelens
.venv/bin/python -B -m scripts.run_benchmark_case --config "$case_input" \
  --run-id "$run_id" --output "$archive" --report "$report"
```

The case JSON contains the `identity` fields from the licensed queue and
environment receipt. It also contains `repository`, `fixed`,
`buggy_reference`, `patch`, and `lockfile`. Relative paths resolve
against the JSON directory. Optional fields declare collected test
modules, retained fixed test modules, changed test data and its
consumers, verified grammar fixtures, pinned documentation links, and
case-scoped coverage export. The command uses fresh, disjoint output
directories for the attempt and report.

The report computes each setting's test-prefix and time cutoff from its
eligible fixed test population. Ranking elapsed time includes source
analysis, feature construction, ranking and publication of the ranking
artifacts. The denominator is the median of the three fixed suite
commands. Coverage collection is outside the ranking interval.

## Pinned case queues

The post-gate queue contains 30 new Black entries, four Poetry entries
and 43 pandas entries. Entries identify candidate issues and their source
pins. Cases earn acceptance after sandbox verification and a qualifying
Setting B failure. The publisher's Git inventory for pandas is pinned at
`b62d56c19395c31eda9b9071ed6ad79cbf07f990` and SHA-256
`8266560c32024418de52ac830e6d8a042951e5a6b15ed4f9c3cae060a69eeb08`.
Black and Poetry reuse the versioned Zenodo metadata pins with gate
attempts and the prior Black pilot removed.
[Case queue](../reports/post-gate-2026-11-29/queue.json) ·
[Project selection](decision-log.md#agent-decided-pandas-as-third-project)

The first pandas entry is #13509. Its fixed commit is
`e31f981d23c932c1679e7a893b01d7f6d936af5a`, with parent
`042b6f00ad691345812e61bb7e86e52476805602`. The publisher's
regression suite is `pandas/tests/indexing/test_floats.py`.
Pandas case configurations set `suite_modules` to the publisher's
pinned pytest modules. The command checks exact queue membership and
test scope, and the archive names the scope used for scoring. Checkout
metrics apply to Black and Poetry. Pandas metrics apply to the modules
named in each case report. [Deviation log](deviations.md)

### First sandbox-verified pandas case

REAL DATA run `study-pandas-13509-r5-20261129` is accepted. All 13
tests passed on each of the three fixed-revision baselines. On the
reversed checkout, `TestFloatIndexers::test_floating_tuples` failed
and the other 12 tests passed. Setting B has one positive. Setting A
has zero positives and undefined ranking scores.
[Case report](../reports/post-gate-2026-11-29/pandas-13509/REPORT.md) ·
[Fixed pytest receipt](../reports/post-gate-2026-11-29/pandas-13509/pytest-baseline-1.json) ·
[Reversed pytest receipt](../reports/post-gate-2026-11-29/pandas-13509/pytest-changed-tests.json)

The test image uses the pinned CPython 3.7.17 and 20 hash-locked
wheels. The compiler built 16 extensions from the fixed revision.
The fixed and parent trees share their native build inputs for this
issue. Git export substitutions were restored to their committed
bytes before verification. The accepted archive separately records
the four unchanged Python 2 utilities skipped by static analysis.
[Test image and source pins](../reports/post-gate-2026-11-29/pandas-13509/test-image-receipt.json) ·
[Snapshot correction](../reports/post-gate-2026-11-29/pandas-13509/snapshot-correction.json) ·
[Checksum manifest](../reports/post-gate-2026-11-29/pandas-13509/SHA256SUMS)

## Replay a baseline checkpoint

Use one finalized archive per case. Include exclusions. The command
replays the frozen scoring rules and records the attempt IDs used in
the per-project and pooled estimates. Comparisons among the three
baselines are descriptive. The candidate comparisons require a
completed leakage-checked evaluation.

```bash
.venv/bin/python -B -m mergelens.report.benchmark \
  --output "$fresh_summary" "${case_archives[@]}"
```
