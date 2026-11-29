# MergeLens prototype limitations

Ordered by the risk of drawing the wrong conclusion from the prototype.

## Evidence is limited to generated fixtures

- **TOY DATA** cases are deterministic and deliberately link changed
  functions to tests that cover them. Strong coverage scores are expected
  in this fixture design. Real ranking quality, label yield, scalability,
  reproduction rates, and ranking overhead remain unmeasured.
- The real-case inventory and substitute brief are drafts. Dataset terms,
  project and case selection, the approved environment pins, and the gate
  criteria remain open. The study gate, real benchmark, mutation setting,
  ML ranker, and agent layer are pending. [Readiness checklist](next-steps-real-cases.md)

## Measures are provisional or sensitive to the run

- **PROVISIONAL** Recall@K, recall at time budget, time to first failure,
  and missed-failure rate use toy definitions and cutoffs. The analysis
  plan remains unfrozen. The toy confidence intervals and paired tests
  describe the generated sample and timing observations.
- Fixed test durations come from one coverage run. Time-based scores and
  the benchmark coverage ranker's duration tie-break can vary across
  machines and reruns. The standalone rank command uses test IDs for ties.
- The prototype uses its own statistics implementation. The locked NumPy
  and SciPy additions and an independent SciPy comparison remain pending.
  [Evaluation notes](STATUS.md#step-7-evaluation)

## The runner and data model target the toy workflow

- Static import features miss dynamic loading. Binary and rename-only
  changes fall outside the toy parser, and Git-quoted paths remain limited.
  Whole-file equality determines test provenance. The evaluation overlay
  copies test modules. Shared fixtures, changed helpers, and co-located
  source and tests need reviewed handling before real cases.
- Older runs lack the collection-time provenance needed by the stored
  rank command. A compatible archive records the fixed commit and hashes
  of coverage and test history. Docker uses a private snapshot, and users
  should keep the source stable during staging.
- The runner's snapshot, scratch, artifact, and timeout budgets were
  exercised on toy code. Larger cases need reviewed budgets. Docker
  must use a local Unix endpoint. Image tags and OS dependencies can
  change on rebuild. Each benchmark records its actual image ID.
- The local wheelhouse targets the verified Linux and Python environment.
  The Git clone omits the wheelhouse, cached artifacts, and Docker image.
  WSL is the verified runtime and the native Windows fallback has
  limitations with POSIX locks, Docker, and Linux wheels. Preflight tests
  one outbound TCP route and can leave Docker Desktop storage unmeasured.
  [Runtime notes](STATUS.md#known-weaknesses-and-open-questions)

## Verification covers named behaviors

The verifier runs a finite suite and checks registered mutations. Known
coverage gaps include Docker socket edge cases, input staging and snapshot
races, Docker lifecycle and artifact rejection, and finer-grained manifest
and record validation. Other gaps cover reverse patch and Git restrictions,
coverage and observation parsing, stability and label completeness, ranking
receipt checks, stored provenance and CLI errors, baseline scores and seed
repeatability, statistical boundaries, report completion and rendered JSON
commits, preflight thresholds, and toy-adapter integration. The inventory
distinguishes behavior tests from dedicated mutation checks.
[Remaining coverage gaps](../TASK2.md#uncovered-or-partially-covered-checks)
