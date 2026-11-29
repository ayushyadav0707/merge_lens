# Real-case readiness checklist

## Before scheduling Day 1

- [x] Adopt the substitute brief and pin the licensed replacement pilot. [Working brief](substitute-brief.md) · [Black #1493](replacement-pilot.md)
- [ ] Before the broader gate, verify terms for the actual dataset material used and pin the ordered queues. The third project is a later gate decision. [Gate prospects](replacement-pilot.md#gate-potential)
- [ ] Provide pinned Python, OS and dependency inputs, and a test invocation for each environment. Stage the approved case inputs locally before starting the pilot.
- [ ] Run `bash scripts/preflight.sh` in WSL and record the verdict. Resolve any `NOT READY` reasons, then run `bash scripts/verify_all.sh`. A `READY` verdict covers host capacity and connectivity. The approvals above establish the research scope.
- [ ] Identify any image build that needs the network. Approve its exact base-image registry, OS package sources, and dependency sources for the build window. Record the resulting image ID and lockfile hash. The preflight makes one TCP connection without transferring application data. Reproduction, tests, ranking, and reporting run offline.

## Dataset adapter contract

`DatasetAdapter.adapt` returns an observed `CaseRecord` and the forward fix
patch path that `reproduce` can apply in reverse to the fixed tree. It uses
the actual patch result, stability counts, and exclusion reason from the
benchmark. Keep a candidate in the inventory until the observations needed
for its manifest row exist. The toy benchmark uses `ToyAdapter`.

A future BugsInPy adapter needs the following inputs. Confirm each format
against the approved, locally supplied dataset revision before writing the
adapter.

| Adapter input | Format to verify |
| --- | --- |
| Case ID, project, source and pinned dataset revision | The tracked inventory supplies the candidate identity and dataset pin. Check the approved local staging against those values. |
| Fixed and buggy commits | The tracked inventory supplies both commits. Their local source trees and patch orientation still need verification. |
| Fix patch suitable for reverse application | **UNVERIFIED** — Whether a patch is supplied or must be derived from the two revisions, its orientation and path prefixes, and any changes the patch format cannot express. |
| Python, dependencies and build inputs | **UNVERIFIED** — How the dataset records Python versions, requirements, locking inputs, OS packages, and build steps. Compute the lock hash from the actual pinned inputs and record the built image ID. |
| Test commands and test targets | **UNVERIFIED** — How test instructions, node IDs, and fixed versus buggy test changes are represented. Generate stability and failure observations in the MergeLens runner. |

## Offline single-case execution

The shared `StagedCase` and `run_staged_pilot` library interface accepts
a local Git store, detached fixed and buggy file trees, a forward patch,
the pinned `CaseIdentity`, and a separate, fresh output directory. Pass the
resolved lockfile and the exact local Docker image ID from the case build
receipt. The runner checks the lock's SHA-256 against the identity and
uses Docker's local-only image policy. Use the provisioning receipt to
establish that the image was built from that lock.

Keep the full fixed suite. For Black #1493, pass `tests/test_black.py` in
both `required_test_files` and `preserve_test_files`. The pilot checks
each fixed baseline and coverage collection for that file. Required and
preserved modules must be in the pinned fixed tree and collected by
pytest. Confirm that collection includes the expected regression node.
Pass the four named raw formatter files as `analysis_fixtures`. MergeLens
checks that they are unchanged at both pins and excludes them from AST
analysis while preserving them in the test checkout.
[Exact test ID and fixture paths](replacement-pilot.md#local-preparation-evidence)

A completed attempt has a `cases.jsonl` row and a `run.jsonl` completion
record in the output directory, as well as the applicable ranking,
label, provenance and cost evidence. An infrastructure abort can leave
diagnostics in that directory with the completion record absent. Keep
that directory and use a fresh output directory and run ID for a retry.
Pilot scores use the existing provisional cutoffs until the analysis
plan is frozen.

The generated **TOY DATA** smoke `legacy-6cq3vi6t` exercised this
interface on the pinned Python 3.8.3 harness. It verified nested
parameterized tests, full-suite collection, source-only reversal,
rankings before changed outcomes, and the attempt archive. Its local
receipt and replay script are under `.pytest_cache/p1-staged-pilot/`.
Black #1493 subsequently completed as an accepted real-case pilot with
143 collected tests, three passing baselines, and fixed/reversed
regression receipts. See [the real-case result](real-case-black-1493.md)
and [saved report](../reports/black-1493/REPORT.md). The broader gate
used the pinned Black and Poetry queues. The gate concluded with ADJUST,
and the post-gate analysis plan is frozen.
[Gate inventory](gate-inventory.md) · [Gate decision](gates/gate-memo.md)
[Legacy harness receipt](environment-locks/python-3.8.3-legacy-harness.json)

## Revision verification

The generated case path now checks the fixed and buggy snapshots against
the full commit IDs in the local Git store before starting the sandbox.
Stage raw regular files outside the Git metadata directory. Match the
pinned inventory, file contents and executable bits. The check rejects
extra files, absent files, symlinks and unsupported Git tree entries.
Keep the staged directories private for the duration of the run. The
check compares their contents when performed.

A clean Git application can still produce the wrong revision. Verify the
reversed tree before rankings are saved. When deliberate source-only
reversal leaves fixed test files behind, allow only explicitly identified
test modules whose bytes and executable mode match their fixed commits.
Record the source-only scope in `reproduction.json` through its patch
SHA-256 and list of preserved fixed test paths. A failed comparison
records `patch did not apply` and its diagnostic. If Git itself applied
the patch, the manifest retains that fact in `reverse_patch_applies`.
The toy generator derives its allowed paths from its generated test
inventory. A real adapter must establish the allowed paths for its
own pinned case.

## Per-case timebox and exclusions

- [ ] Pin the case ID, dataset revision, commit pair, environment and attempt ID before building. Apply the working brief's 60-minute setup limit and count up to 15 minutes of cumulative dependency installation within it. Preserve the elapsed time, build logs and stop reason.
- [ ] Stop installation at the cap and record `timeout`. Record a build or install failure before the cap as `install failed`. Append an excluded manifest row with the known provenance and nulls for unmeasured fields, including the patch result and test counts when neither step ran.
- [ ] Keep the existing 30-minute sandbox budget for the subsequent case run. Record reverse application failure as `patch did not apply`, unstable suites as `suite unstable`, cases with no qualifying failure as `no failing test`, and case-run timeouts as `timeout`. Link the diagnostic logs and save the rankings before collecting changed outcomes.
- [ ] Preserve excluded attempts and their logs. Record any approved replacement or corrected rerun under a new run ID.

## Cost evidence

Each sandbox execution receipt records wall time in seconds, including
runner staging and cleanup. The case receipt `case-evidence.json` links
the outcome, elapsed case time, sum of sandbox command times, and saved
artifact bytes to the case and run IDs. The case elapsed time covers the
pipeline through scoring or exclusion. It uses a monotonic clock.

Artifact bytes are logical file sizes in `observations/`, `ordering/`,
and the saved reproduction, rank-input, history, label and exclusion files
present when the case receipt is written. The manifest and run records
are archived after this measurement. For the pilot, measure setup,
installation, image storage and peak scratch separately. Those
measurements remain pending.

## Report a completed staged case

Export a completed single-case archive after `run.jsonl` and its
manifest have been written. The reporter reads saved labels, fixed
test durations and ranking orders. It checks the run and case IDs,
the fixed test-history hash and the setting membership. It replays
the existing scoring functions, including the mean over the saved
random permutations. The Markdown contains the scores, cost and
provenance. The JSON preserves exact APFD fractions, per-test labels,
rankings, reasons and hashes of the inputs read.

Early exclusions retain their measured evidence and reason. Cases
that reached scoring with zero positives retain undefined scores.
The pilot continues to use the provisional recall and timing cutoffs.

Generate the report from the existing **TOY DATA** archive in WSL.

```bash
cd /home/ayush_yadav/mergelens
archive="$PWD/.pytest_cache/p1-runtime-image/assembled-pilot-w30lp5ow/evidence"
work=$(mktemp -d "$PWD/.pytest_cache/staged-report-XXXXXX")
.venv/bin/python -B -m mergelens.report.case --archive "$archive" --output "$work/report"
```

The export of `assembled-pilot-w30lp5ow` under
`.pytest_cache/p1-case-report/generated-report/` replayed two Setting A
positives and three Setting B positives. A second export matched every
report byte and the original archive hashes matched their pre-export
values.

## Measured starting point

The saved toy run completed 12 cases in **99.79 seconds**
from the `run.jsonl` timestamps, or **8.32 seconds per case** averaged across
the run. The archived run occupies **12.80 MiB** of allocated WSL disk
(`du -sB1`), or **1.07 MiB per case** including the shared report and manifest.
Individual case directories ranged from **0.68 to 0.71 MiB** in apparent size
(`du -sb`). These figures use a prebuilt image and include saved artifacts.
Image building, Docker storage, and peak scratch space have separate costs.
Measure install time, case-run time, artifact bytes, and disk headroom on the
first approved real case before estimating the rest of the pilot. [Saved toy run results](TOY-RESULTS.md)

## 21-day gate checklist

Start after the approvals above. Use the approved brief or substitute for the
gate thresholds. The PRD's provisional target is at least ten reproduced cases
across at least two projects. The milestones and day-21 hard stop follow the
project workflow. [MergeLens Workflow](MergeLens%20Workflow.md)

| Day | Checkpoint |
| ---: | --- |
| 1 | Confirm the pinned inventories, case IDs, gate criteria and decision owner. |
| 2 | Record preflight capacity and verify the local sandbox. Map the approved dataset fields to the adapter contract. |
| 3 | Build the approved images in the build window. Record pins, image IDs and the first build costs. |
| 4 | Attempt the first case in each project. Review the environment and artifact costs. |
| 5 | Attempt each project's second case and record successful reverse applications and exclusions. |
| 6 | Attempt each project's third case and review progress against the reproduction target. |
| 7 | Attempt each project's fourth case and check the saved observations and logs. |
| 8 | Attempt each project's fifth case. Close the reproduction inventory and record any approved replacements. |
| 9 | Extract stability observations and audit the fixed-revision coverage inputs. |
| 10 | Verify that ranking is saved before changed outcomes are read. Extract and check the labels. |
| 11 | Compare Setting A and B label yields, including zero-positive cases and exclusions. |
| 12 | Review yield and cost with the decision owner. Record the approved frozen analysis plan and its hash if authorized. |
| 13 | Save the random baseline orders with the approved seeds. |
| 14 | Run the changed-file baseline and check the saved reasons and orderings. |
| 15 | Run the coverage baseline and measure ranking overhead. |
| 16 | Conduct the separately approved mutation pilot if authorized and keep its results labelled synthetic. |
| 17 | Generate the per-setting and per-project metric tables and intervals. |
| 18 | Generate the first curves and review sparse labels, exclusions and overhead. |
| 19 | Reproduce the headline comparisons from the saved artifacts and audit the revisions. |
| 20 | Assemble the evidence for the decision owner, including failed attempts and open questions. |
| 21 | Record the owner's go, adjust, stop or switch decision and close the gate. Follow the Workflow's stop branch if setup is still the main activity. |
