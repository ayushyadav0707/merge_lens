# MergeLens gate preparation

The recorded gate clock starts on 29 November 2026, with the first date
counted as day 1. That places day 12 on 10 December and day 21 on
19 December IST. Stage the ordered inventory before enrolling gate
cases. Black #1493 remains a separately recorded pilot.
[Working brief](substitute-brief.md) · [Analysis plan draft](analysis-plan.md)

## Real Black CLI and coverage reuse

The CLI initially rejected Black's intentionally invalid Python
grammar samples. The fix allows explicit repository-relative fixture
paths and validates their committed contents and modes on both ends of
the diff. The other Python files still undergo AST parsing.

Both comparisons used fixed base `2471b9256d9d9dfea1124d20072201693b9b0865`,
the coverage and history from Black pilot `black-1493-r2-20261129`, and
only the four unchanged grammar fixtures from its provenance record.
Each of the 143 tests appeared once with a nonblank reason and advisory
wording. Three CLI invocations per diff returned byte-identical output.
The same coverage hash was verified before and after ranking.

| Upstream comparison head | Receipt run ID | Median CLI time | CLI time / median fixed suite |
| --- | --- | ---: | ---: |
| `f90f50a7436ca13517933c290ef007e7cb2e7258` | `black-rank-reuse-20261129` | 1.156 s | 7.7% |
| `d3cc63316b10c3ddc0e6a97a71130f30598ba5ef` | `black-rank-reuse-ancestor-20261129` | 1.468 s | 9.8% |

The denominator is the 14.941 s median of the three fixed sandbox
baseline commands, including sandbox setup and cleanup. Fixed coverage
collection took 33.960 s and context export took 2.347 s. Those costs
were outside the ranking measurements. Reuse is demonstrated for one
coverage-bearing base across two diffs. A different base still needs
its own bound coverage and test history.
[Comparison receipts](../reports/black-1493/cli-comparisons.json) · [Pilot inputs](real-case-black-1493.md)

## Synthetic mutation feasibility pilot

Run `black-mutation-r2-20261129` negated five coverage-selected branches
on distinct lines of Black Primer's result summarizer. The unmutated
control passed all eight unchanged tests. All five mutants were killed
by the same test's call-phase failure. The five sandbox checks took
about 12.0 seconds combined. This measures feasibility for one function,
one operator and one environment. Broader Setting M still needs
module-stratified sampling, separate scoring and evaluation if the
gate permits it.
[Mutation receipt](../reports/black-1493/mutation-feasibility.json) · [Tool decision](decision-log.md#agent-decided-mutation-feasibility-pilot)
