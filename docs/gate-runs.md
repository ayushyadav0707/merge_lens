# Gate attempt evidence

The registered Black and Poetry cases use the PyBugHive v1.0.0 archive
pins. The machine-readable ledger links each attempt to its source
commits, environment, coverage stages, label counts, and case report.
[Gate inventory](gate-inventory.md) · [Attempt ledger](../reports/gate-2026-11-29/attempts.json)

On 29 November, the gate sample reached ten accepted cases. All ten
had at least one Setting B positive. Setting A had zero positive cases
and its metrics are undefined.

| Project | Accepted issue IDs | Median fixed coverage collection | Median context export |
| --- | --- | ---: | ---: |
| Black | 46, 55, 59, 60, 95 | 8.05 s | 3.09 s |
| Poetry | 2657, 3098, 3112, 3115, 3213 | 101.40 s | 2.65 s |

Poetry exports cover the changed Python paths, while Black exports are
full. The last Poetry primary and first reserve overlapped in time.
The ledger retains per-run elapsed times with this context.

For Setting B, provisional mean single-fault APFD across the ten cases
was 0.525 for random, 0.440 for changed-file, and 0.970 for
coverage-based ranking. The coverage baseline's case bootstrap
95% interval was 0.937–0.991. The aggregate links the run IDs and
includes the per-project intervals. [Provisional aggregate](../reports/gate-2026-11-29/preliminary-summary.json)

Poetry #3077 was excluded when the reversed checkout produced zero
failures among stable tests. For #3079, the fixed
regression test module imports `SitePackages`, which is absent in
the reversed code. Pytest exited 4 during changed-state collection
and the attempt was excluded as `suite unstable`.
The ledger contains 15 completed attempt records and the early Poetry
coverage export abort, with its own run ID. [Attempt ledger](../reports/gate-2026-11-29/attempts.json)

## Fixed-state evidence

The Black #46 environment initially could not import the mounted source
under pytest. The corrected environment uses a hash-locked wheel that
adds `/repo` to the interpreter's search path. Both attempts are recorded
with separate run IDs. Black #74 and reserve #80 stopped during input
verification because their pinned documentation links were absolute.
Reserve #95 runs with a declared list of unchanged relative documentation
links. Each link remains subject to the snapshot and sandbox checks.

Poetry #2657 used the exact Python 3.8.17 interpreter and a hash-locked
environment. Two source-only dependencies were built offline with a
locked backend. The full suite coverage database was saved even though
the first attempt exceeded the JSON transfer limit. The retry exported
the changed Python file's contexts. The per-run reproduction receipt
identifies this scope. General-purpose ranking uses full base coverage.

Keep accepted cases and excluded or aborted attempts with their
individual run IDs. The complete local archives, acquisition logs,
wheel builds, locks, source snapshots and staged run scripts are under
`.pytest_cache/gate-2026-11-29/`. Export an independent report into a
fresh directory from the case archive named in the attempt ledger.

```bash
cd /home/ayush_yadav/mergelens
archive=.pytest_cache/gate-2026-11-29/black-46/gate-black-46-r2-20261129
replay=$(mktemp -d "$PWD/.pytest_cache/gate-report-replay-XXXXXX")
.venv/bin/python -B -m mergelens.report.case --archive "$archive" --output "$replay/report"
cmp "$replay/report/REPORT.md" reports/gate-2026-11-29/attempts/gate-black-46-r2-20261129/REPORT.md
cmp "$replay/report/report.json" reports/gate-2026-11-29/attempts/gate-black-46-r2-20261129/report.json
```

## Gate calendar

The plan freeze is due on day 12, 10 December 2026 IST. The day-21
decision is due on 19 December 2026 IST. The accepted sample meets
the case-count threshold. Its Setting A yield is below the six-case
GO threshold. The day-21 memo will apply the remaining decision criteria
to the recorded outcomes.
[Analysis plan draft](analysis-plan.md) · [Gate criteria](substitute-brief.md#day-21-gate)
