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
