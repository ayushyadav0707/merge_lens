# Prototype status

## Real-case update (29 November 2026)

The licensed Black #1493 P1 pilot completed as accepted with a locked
offline Python 3.8.3 image, 143 collected tests, and three passing fixed
baselines. The expected regression passed on the fixed checkout and
failed on the reversed checkout. Setting A had zero positive labels, so
its metrics are undefined; Setting B's scores are single-case and use
provisional cutoffs. The gate sample and analysis-plan freeze have not
started. [Case result](real-case-black-1493.md) ·
[Markdown report](../reports/black-1493/REPORT.md)

## Step 2. Sandbox runner and seed fixture

The runner builds a Docker CLI argument list from four allowed command forms, creates
an offline container, applies 2 CPU and 4 GiB limits, mounts a private read-only
copy of the fixture, and exports regular single-link results from capped
in-memory scratch. The runner disables nested bind mounts, rejects special files
during staging and uses an empty Docker client configuration. Docker startup
failures surface separately from project exit codes.
The seed fixture has two tests and a fix patch for one arithmetic regression.

Run in Ubuntu with the required tools already available.

    docker build -t mergelens-base:py311 mergelens/runner
    uv run --offline --locked pytest
    uv run --offline --locked pytest -m sandbox

See BLOCKERS.md for the live Docker and git restrictions in the implementation session.

## Step 3. Reverse-patch reproduction

The reproducer checks and applies the reverse patch in a disposable copy of the
toy fixed tree. A failed patch leaves no buggy checkout and can be recorded as
patch did not apply through the existing CaseRecord writer.

## Step 4. Analysis, collection and records

Analysis extracts fixed-side changed lines and enclosing AST functions, and resolves
imports within the fixture. Collection runs pytest-cov and coverage.py in separate
sandbox invocations. It joins coverage contexts to exact pytest node IDs and sums
pytest phase durations. TestRecord, FeatureRow, RankingResult and RunRecord validate
their fields and append to locked JSONL streams with unique record keys.

## Step 5. Baseline classification and labels

Three fixed runs classify tests. Setting A uses stable tests from byte-identical
test modules in the buggy revision. Setting B uses all stable tests. For labelling,
a separate evaluation checkout overlays the fixed test modules on reversed source.
Failure in any pytest phase on the reversed source is a positive label.

## Step 6. Baselines and leakage check

Random generates 1,000 seeded permutations per case and setting. Changed-file
uses path and transitive import matches and breaks ties by test ID. Coverage-based
counts covered changed lines and follows the TDD's duration-then-ID tie-break.
The guard checks each setting's complete, saved rankings, features and random
samples against the requested run and case before the changed-observation
callback can run.

## Step 7. Evaluation

APFD uses the one-based position of the first positive and the TDD half-test
correction. Confidence intervals are 95% percentile intervals from 10,000
case-level resamples. Paired Wilcoxon uses midranks and drops zero differences.
APFD and the 1,000-order random APFD mean stay exact through the comparison.
Reports serialize APFD as a decimal number.

The following toy definitions are provisional.

- **PROVISIONAL Recall@K** divides the positives in the first K tests by all positives.
- **PROVISIONAL recall at time budget** divides the positives whose tests finish
  by the budget in rank order by all positives.
- **PROVISIONAL time to first failure** sums durations through the first positive.
- **PROVISIONAL missed-failure rate** is one minus Recall@K at the stated K.

A setting with zero positives has undefined metrics. Its result rows retain a
positive count of zero and blank metric values. It contributes to the report's
zero-positive count. Metric and comparison denominators use defined values.
A zero-positive Setting B keeps the existing case exclusion of no failing test.

## Step 8. Toy benchmark

Run bash scripts/run_toy_benchmark.sh after building the local image. Seed 773
selects 12 distinct regressions across four Python modules and 12 failing-test
positions. The runner records fixed observations, produces rankings before
changed labels, and evaluates both settings. Every invocation gets a distinct
run directory under tests/fixtures/.pytest_cache/toy-runs, with exact commits,
logs, the case and run manifests, rankings, labels, results.csv and reports.

### TOY DATA results

The full WSL Docker benchmark completed at clean commit `7d09179`. All 12
toy cases were accepted and scored in both settings. Coverage-based ranking
put a failing test first in every case and achieved mean APFD of 0.95833 in
Setting A and 0.95994 in Setting B. Recomputing the scores from saved artifacts
matched all 72 score rows, 30 bootstrap intervals, and six paired comparisons.
The report includes the exact buggy and fixed commits and the local run path.
[TOY DATA results](TOY-RESULTS.md)

## Verification

Run `bash scripts/verify_all.sh` from the repository root with the local toy
image and offline wheelhouse available. It runs the default and sandbox suites,
then checks one-line changes against targeted tests in a temporary copy.
The checks cover both coverage tie-break keys, changed-file ties, the all-order
random average, ranking-file hashes, the pipeline's outcome-read boundary,
manifest locks and the sandbox's mount allowlist.
It also checks Docker for leftover MergeLens containers and checks Git status.
A clean workspace supplies the mutation copy from Git HEAD.
Both pytest suites must exit successfully with zero skips. The verifier checks
their JUnit reports for skips during collection and test execution. Pytest
deselections and expected failures retain their usual meaning.

### Offline wheelhouse and latest WSL verification

#### Delivery package

On 29 November 2026, a local fresh clone of the delivery package at
`78cb608` could not run `uv sync --offline --locked` until it received the
ignored wheelhouse. Copying the wheelhouse and following the README
checksum and install commands resolved the prerequisite. The clone ran
`bash scripts/verify_all.sh` with these final suite counts.

```text
319 passed, 4 deselected in 18.36s
4 passed, 319 deselected in 23.22s
VERIFIED
```

The two additional default tests cover the delivery demo. The run caught
all 103 existing mutations, with zero skips, no leftover containers, and
a clean worktree. [Offline install](../README.md#2-install-offline-from-the-repository-root)

`bash scripts/demo.sh` accepted all 12 **TOY DATA** cases. It wrote
byte-identical rank outputs and Markdown and JSON reports. The demo
run ID was `37d113c77d0f441c82ee27dc1228b100` and the export ID was
`2b733585b5df4688aaf81f47a67276d0`. The fixtures favor direct coverage
of the generated changes. Real ranking quality remains unmeasured.
[Toy results](TOY-RESULTS.md) · [Submission summary](SUBMISSION.md)

At the earlier delivery-freeze checkpoint, the proposed FastAPI case had
been skipped before setup, the substitute brief was a draft, and BugsInPy
licence evidence was unverified. This historical status was superseded by
the licensed Black #1493 pilot recorded above. BugsInPy remains outside the
tracked delivery. [Earlier checkpoint](BLOCKERS.md#earlier-delivery-checkpoint)

#### Delivery freeze

On 29 November 2026, `bash scripts/verify_all.sh` verified commit
`a25b264b9c7dea006c4291fd38e69ed4595b6b27` in Ubuntu WSL.

```text
317 passed, 4 deselected in 7.94s
4 passed, 317 deselected in 23.26s
VERIFIED
```

The captured output contains 103 successful mutation checks. The
verifier also reported a clean worktree and no leftover containers.

Commit `2c78716` pins Typer 0.27.0 in `pyproject.toml` and `uv.lock`.
The lockfile uses the repository-relative wheelhouse
`.uv-cache/typer-wheelhouse-0.27.0/`. The wheelhouse is Git-ignored, so
provide it with the locked wheels and build backend before bootstrapping a
fresh checkout offline. [Lockfile](../uv.lock)

    uv lock --offline --check
    bash scripts/verify_all.sh

The offline lock check passed, and a fresh WSL environment installed Typer
0.27.0 from the wheelhouse even with an empty uv cache. Both `rank` and
`report` CLI smoke tests passed.

The WSL verifier at `4ea3f45` ended in `VERIFIED` with 317 default tests,
4 live Docker tests, 103 mutation checks, and zero skips. The worktree was
clean, and no MergeLens containers remained.

The toy run `7eeba4df9d7e4e059505ef0c7309858e` accepted all 12 cases.
Each of the 36 case and ranker combinations produced byte-identical CLI
results across two invocations. The report command exported Markdown and
JSON under report ID `d7cfc7432a6e4c7e970367ebeccd34d1`. The source artifact
hashes remained unchanged and no containers remained after the benchmark.

The verifier now checks runner argument and timeout validation, the exact
container environment, cleanup after a timed-out create, and report source
identity and export recovery. The report exporter encodes both documents
before it creates the destination, so text that cannot be encoded as UTF-8
fails before publication. [Mutation inventory](../TASK2.md#phase-0-mutation-inventory)

Six mutation checks cover the archive data filter, nested link rejection,
the single-site requirement, byte restoration, test identity, and pytest
exit status. The verifier now rejects a failure from a similarly named
test. [Mutation inventory](../TASK2.md#phase-0-mutation-inventory)

Regression tests and mutation checks closed the four verifier verdict gaps.
Verification fails for missing or invalid JUnit reports, nonzero exits in
either test suite, leftover containers, and a dirty final Git status.
[Verdict regressions](../tests/test_verifier.py#L279)

The skip-enforcement gap is closed. The regression covers skips in either
suite and during collection, and the verifier catches a mutation that disables
the skip check. [Verifier tests](../tests/test_verifier.py#L176)

Regression tests and mutation checks closed the four confirmed gaps:
Recall@0, the bootstrap lower confidence endpoint, large-sample Wilcoxon,
and the three-second preflight TCP timeout.
[Closed test gaps](../TASK2.md#confirmed-test-gaps-now-covered)

### Earlier verification

An earlier WSL run at `7d09179` reported `VERIFIED` with 188 default
tests, four live Docker tests, all 20 mutation checks, a clean worktree, and
no leftover MergeLens containers.

Ubuntu and Git Bash startup were blocked during initial implementation. The verifier body ran
with bundled Windows Python 3.12 and cached pytest. Its
[captured output](verify-all-output.txt) includes the outcomes and the final
verification line. The accepted manifest suite encountered a Linux-native
Hypothesis dependency on that runtime. Two new tests for POSIX manifest and
record locks skipped. All four sandbox tests encountered unavailable Docker.

The initial session could not stage changes at `.git/index.lock`. Red and green
test runs took place in the working copy before the user committed Step 1 at
`8193b1b` and the prototype at `7d09179`. See
[BLOCKERS.md](BLOCKERS.md) for the CLI, network and Git details.

## Known weaknesses and open questions

- The WSL verifier passed isolation, timeout, out-of-memory handling, and
  the one-case pipeline. The tool records the local image ID. The base tag
  and apt packages can change between builds.
- The Docker client uses the default local Unix socket or an explicitly set
  local Unix DOCKER_HOST. Keep the source checkout stable during staging
  for reproducible content. Docker mounts the completed private copy.
- Static import links miss dynamic loading. Binary and rename-only patches are
  outside the toy parser. Test provenance uses whole-file equality, and the
  evaluation overlay copies test modules. Shared fixtures, changed helpers and
  co-located source and tests need explicit handling before real cases.
- The snapshot and transfer budgets are sized for the toy benchmark. A future
  case that exceeds them needs an explicitly reviewed budget.
- Fixed durations come from one coverage run. Time-based measurements and
  duration tie-breaks can shift when the same case is run again.
- The provisional metrics, cut-offs, seed derivation and statistics choices
  are recorded in [decision-log.md](decision-log.md). The locked NumPy and SciPy
  addition and comparison against SciPy remain pending.
- Real case IDs, environment pins, dataset provenance and the gate decision
  criteria require the inputs in [next-steps-real-cases.md](next-steps-real-cases.md).

## Observed verification result

The fallback run reported 50 passing tests, two POSIX skips and one collection
error in the default suite. The sandbox suite encountered the same collection
error and four Docker startup failures. Nine of ten mutations were caught.
The duplicate-case-ID test could not collect under Windows. The container
listing and Git cleanliness checks also failed. The final result was
NOT VERIFIED.

## WSL review and follow-up

The WSL review reported 163 passing default tests, 10 caught mutations and a
clean container listing. The four live tests initially failed at Docker start.
The reported worktree changes also failed the cleanliness check.

The follow-up disables compression for the one-file local log driver and reads
the Docker state after start. The live isolation fixture now sets synthetic host
environment and proxy values, checks the standard Docker socket paths and
requires EROFS on a writable canary file in the mounted checkout. The remaining
review fixes cover exact paired APFD, ranking receipt provenance, tests for the
changed-file tie-break and all-order random mean, and visible zero-positive rows.
[Docker logging options](https://docs.docker.com/engine/logging/drivers/local/) ·
[Docker proxy configuration](https://docs.docker.com/engine/cli/proxy/) ·
[Docker recursive binds](https://docs.docker.com/engine/storage/bind-mounts/#recursive-mounts)

The focused follow-up suite passed 44 tests. The Windows fallback verifier
reported 63 passing tests and two POSIX skips. Eleven of twelve mutations were
caught, including both new checks. The accepted manifest suite and duplicate-ID
mutation could not load the Linux-native Hypothesis extension. WSL startup
still returns access denied, so the live Docker checks and container listing are
pending for that fallback. Its final result was NOT VERIFIED. [Captured follow-up output](verify-review-output.txt)

## Earlier WSL verification and test updates

An earlier WSL run passed 176 default tests, all four live Docker tests and all 12
then-current mutation checks. The container listing was empty.
The Git cleanliness check was the sole failure.

The receipt guard now uses the same canonical path as ranking persistence.
The strengthened tests distinguish both coverage sort keys, check a byte
change that preserves the meaning of a ranking file, and exercise contention
against independently acquired shared and exclusive manifest locks. A separate
test requires two independent readers to share the lock. The pipeline test plants stale data at its actual output paths and checks the
serialized fixed-state feature rows before changed outcomes are collected.
The sandbox tests check exactly two caller-specified mounts and inspect the
live mount table for nested mounts and mounted socket files.

The follow-up Windows run passed 66 tests and skipped five platform-specific
tests. Seven targeted mutations were caught, including the extra mount, file
hash, early outcome read and both coverage tie-break keys. The final WSL
verifier passed the symlink regression, manifest lock tests, and updated
live Docker checks.

Approved Step 1 validation now requires a successful reverse patch for accepted
records and rejects repeated JSON keys and duplicate saved case IDs with line
numbers. Appending to a manifest with any of these errors preserves its
existing bytes. The append round-trip uses an excluded case to exercise a
failed reverse patch. The compatibility review found no saved case manifests
in this checkout. Manifests stored elsewhere may require correction if they
contain records the new rules reject.

Five regressions reproduced the validation gaps. After the update, the Windows
serial test harness passed all 115 deterministic manifest tests and caught
both duplicate-ID mutations. The harness used a process-local lock test double
and omitted the Hypothesis property test. The final WSL verifier exercised
native locking and the Hypothesis property test.

## Phase 2 preparation

The Phase 2 spec and offline CLI setup are recorded in [TASK2.md](../TASK2.md).

The manifest audit confirmed that `8193b1b` implements the explicitly
approved tightening of accepted records and duplicate checks.
[Manifest audit](decision-log.md#phase-0-review-of-the-accepted-manifest)

The fixture exclusion is relative to `tests/conftest.py` and
preserves pytest's default recursion exclusions, including `.hypothesis`.
The verifier preserves source symlinks while copying a dirty snapshot and
rejects linked snapshot inputs before mutation. A Docker listing timeout
produces a failed container check and a final verdict.

The latest verifier adds checks for snapshot links, the Docker listing
timeout, capability drop, the privilege restriction, the PID cap, accepted
reverse-patch success, duplicate JSON keys, and the bootstrap upper bound.
The ranking, metric, and record tests now also check concrete receipt
contents, duplicate orders with the correct set of IDs, and specific
validation errors.

The local Windows suite passed 70 tests. Seven tests skipped and four live
Docker tests were deselected. All nine added mutations were caught, including
two manifest checks run with the serial lock test double. The native WSL run
passed 193 default tests, all four live Docker tests, and all 29 mutation
checks. Git cleanliness was the sole failing check before committing.

### Phase 0 runner audit completion

The toy runner mounts a descriptor-checked private checkout capped at
64 MiB and 8,192 entries. Scratch is a 64 MiB, 4,096-inode tmpfs. A Docker
client invocation can capture up to 12 MiB of combined output. Staged
inputs have a 1 MiB aggregate limit. Exported artifacts have an 8 MiB
aggregate limit per
invocation. Exports reject links and are validated before host writes.
Container operations share the case deadline. Cleanup gets a separate
bounded attempt and reports errors.

The verifier exercises the pull policy, swap and read-only root, isolated
client configuration and environment, Unix endpoint, recursive bind
settings, snapshot and scratch limits, safe paths and artifact transfers,
deadline, and cleanup errors. The live toy tests check isolation, scratch
quotas, timeout, out-of-memory handling, and the coverage/label workflow.

## Phase 1. Rank from stored toy data

The ranking library compares two local Git revisions using coverage coordinates
and Python source from the base commit. It reads only the saved test records,
coverage export, and their provenance sidecar from a toy case. It ranks every stored test,
uses the test ID for score ties, and gives each test an explanation.
The benchmark's coverage baseline retains the TDD's duration tie-break rule.

For a generated toy run, use its case's bare Git directory as the repository.
New runs write `rank-inputs.json` before changed tests run. It records the
full fixed commit and SHA-256 hashes of the coverage export and test history.
Ranking verifies the supplied base revision and both inputs against that
record. Use the recorded full commit if Git refs have moved. The case directory
defaults to the repository's parent and can be supplied with `--stored-data`
when the Git checkout is stored separately.

Older toy runs lack that provenance and are retained as historical benchmark
outputs. Run `bash scripts/run_toy_benchmark.sh` with the local image to
generate a new rankable run.

The Typer adapter provides `rank --repo PATH --base REV --head REV` with
`--ranker coverage-based|changed-file|random` and `--format text|json`.
The `mergelens` entry point is registered in `pyproject.toml`. Run this
command from the repository root with the local wheelhouse in place.
[Offline wheelhouse](#offline-wheelhouse-and-latest-wsl-verification)

    uv run --offline --locked mergelens rank --repo path/to/toy-case/git --base HEAD --head 'HEAD^'

The smoke snapshot, unreadable-outcome test, and verifier mutations cover
permutation, ID tie-breaking, and explanations. The Git adapter inherits the
toy patch parser's limits for binary changes and Git-quoted paths.

Before provenance binding, the user's WSL run passed 237 default tests,
four live Docker tests, and 56 mutation checks. All 36 toy case and ranker
combinations gave deterministic, complete rankings in the user review.
Git cleanliness failed, and the Typer CLI smoke test skipped. The review
also reproduced a wrong-base acceptance after moving the saved Git HEAD.

The portable provenance suite passed 52 tests with three platform or dependency
skips and one live test deselected. All three new mutation checks were caught.
The archived toy-01 data was preserved and rejected as unbound. WSL startup
returned access denied before the regeneration command could run.

A subsequent WSL run passed 255 default tests, all four live Docker tests,
and all 59 mutation checks. The Typer CLI smoke test skipped, and Git
cleanliness was the sole failing verifier check before committing. Fresh
toy run `5ee0b403e52b45c5bc933e058a2820b0` accepted all 12 cases. Each
recorded base and both input hashes were verified. All 36 case and ranker
combinations ranked successfully.

Regression checks cover moved refs, modified inputs, missing provenance, and
publication before changed tests run. The `rank` CLI smoke test passed in WSL
with the locked Typer version. [Latest verification](#offline-wheelhouse-and-latest-wsl-verification)

## Phase 2. Export reports from a saved toy run

Run from the repository root with the local wheelhouse in place.

    uv run --offline --locked mergelens report --run-id RUN_ID

Use the benchmark run ID under `tests/fixtures/.pytest_cache/toy-runs/`.
The command reads the completed run's `run.jsonl` and `report.json` and
writes `REPORT.md` and `report.json` under
`tests/fixtures/.pytest_cache/toy-reports/<new ID>/`. Each export gets a
fresh ID and records its source run ID. The benchmark writer and the
export command share the rendering code. Both outputs include the exact
MergeLens commit and the fixed and buggy commits for every case, the
settings, rankers, intervals, exclusions, limitations, and the four
provisional metrics. Markdown labels each table TOY DATA.

The Markdown snapshot and JSON schema tests passed. The export also
preserved the source artifact hashes for a completed 12-case run. Both
new verifier mutations were caught by the snapshot. The earlier Phase 2 WSL
verifier passed 264 default tests, four live sandbox tests, and all 61 mutation
checks with two Typer skips. The latest run passed both CLI smoke tests.
[Latest verification](#offline-wheelhouse-and-latest-wsl-verification)

## Phase 3. Host preflight and toy adapter

Run `bash scripts/preflight.sh` in Ubuntu with `uv` and `docker` on PATH.
It reports the Docker client and local daemon, usable CPU count, RAM, free
space on the repository filesystem and Docker data root, and uv's local and
catalog Python versions. The outbound check makes one bounded TCP connection
without a download. The thresholds and their rationale are in
[decision-log.md](decision-log.md).

The WSL preflight returned `READY` on 27 November 2026. It found 16 usable CPUs,
7.41 GiB RAM, 949.07 GiB free at both storage paths, Docker 29.1.3, and
installed CPython 3.12.16 and 3.14.4. The TCP connection succeeded.

The benchmark uses `ToyAdapter` to produce the validated case record from
observed outcomes and return the existing patch for reverse application. The
[readiness checklist](next-steps-real-cases.md) covers approvals, unverified
future dataset formats, the planned install timebox, toy costs, and the 21-day
gate. Dataset and project selection, the brief or substitute, and gate criteria
still require the user's decisions.
