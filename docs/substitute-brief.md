# MergeLens substitute brief

**Status** AGENT-APPROVED on 29 November 2026 under MASTER-FULL.md.
The owner can confirm or overrule the decision. Execution depends on
applicable dataset terms and the pinned case environment.

## Dataset and projects

- Proposed primary dataset is BugsInPy. Use the local checkout at
  `external/BugsInPy` and the full dataset commit in the case inventory.
  Read the inventory from that commit and keep the pin fixed for the gate.
- Proposed pilot projects are Scrapy and FastAPI. The third project for the
  later sample is an owner decision after the gate.
- PyBugHive is a proposed fallback. Check dataset availability and licence
  terms, record the approved local source and artifact retention terms,
  and get separate approval before switching datasets.
- For P1, Black #1493 uses the verified MIT-licensed upstream pins in
  the replacement pilot record. This replaces the FastAPI bug 4 case
  named in MASTER-FULL.md. The earlier BugsInPy queues are retained as
  provenance. Before enrolling gate cases, establish the applicable
  terms and pin the ordered queues for the projects actually used.
  [Replacement pilot](replacement-pilot.md)
- The gate uses the pinned PyBugHive v1.0.0 Black and Poetry queues.
  Black #1493 remains a pilot because its issue ID falls outside the
  primary and reserve queues. The original BugsInPy queues remain in
  the inventory record. The gate thresholds stay as written below.
  [Gate inventory](gate-inventory.md) · [Source decision](decision-log.md#agent-decided-pybughive-gate-inventory-source)

## Case selection and replacement

- Sort numeric bug IDs in ascending order within each project at the
  pinned commit. List the first five as primary candidates and the next
  five available IDs as reserves. Review and approve both lists before any
  attempts. The five-reserve cap is proposed for review.
- Attempt the five primary candidates in order. If an attempt ends in a
  documented exclusion, use the next reserve in ascending ID order after
  the primary queue. Each reserve replaces one excluded case. An excluded
  reserve also leaves a vacancy that the next reserve can fill.
- Keep every attempt, exclusion reason, and diagnostic log. Stop each
  project at five reproduced cases, when the approved reserve queue is
  exhausted, or at the day-21 hard stop, whichever comes first. Expect
  at most ten distinct attempts per project. Changes to the pin, queue,
  or retry rule require owner approval and a decision-log entry.
- Count each accepted project and bug ID once. A reproduced case has a
  successful reverse patch, stable tests, and at least one qualifying
  failure in Setting B. Setting A positive-label yield is recorded separately.

## Per-case time limits

| Clock | Proposed limit | Start and stop |
| --- | --- | --- |
| Setup | 60 minutes wall-clock | Start when environment preparation for that case begins. End when the pinned environment is ready for the runner. Include checkout preparation, build work, and diagnosis in this clock. |
| Dependency installation | 15 minutes cumulative wall-clock within setup | Count dependency installation during the image build. Stop at 15 minutes of installation or at the setup deadline, whichever comes first. |
| Sandbox case run | 30 minutes wall-clock | Start when the prepared case enters the sandbox runner. Use the existing case budget for baseline runs, collection, and reversed-state testing. |

The setup and sandbox clocks allow at most 90 minutes per attempt. The
15-minute installation clock runs within the setup clock.

Record a breached cap as `timeout` and name the clock that expired. If the
build or installation fails before its cap, record `install failed` and
preserve the error details. Use the allowed manifest reasons for later
exclusions. Store the measured phase and elapsed time in the attempt log,
and leave unmeasured manifest fields null where the schema permits them.
[Existing timebox and exclusion procedure](next-steps-real-cases.md#per-case-timebox-and-exclusions)

## Settings and metrics

- Setting A uses stable tests that existed at the buggy revision and are
  unchanged. Setting B uses all stable tests. Setting M awaits separate
  approval after the gate.
- The pre-gate proposal used Setting A APFD. The recorded ADJUST
  decision uses Setting B APFD for the new evaluation cases. The
  frozen plan defines its cutoffs and preserves Setting A as secondary.
  [Frozen plan](analysis-plan.md) · [Deviation record](deviations.md)
- Compute ranking inputs from the fixed revision and save rankings before
  collecting reversed-state outcomes. Resolve split rules and metric
  cutoffs in the approved plan. [Evaluation and provisional definitions](STATUS.md#step-7-evaluation)

## Day-21 gate

The proposed minimum sample is ten reproduced cases across the two pilot
projects. Close the gate on day 21. Apply the STOP or SWITCH condition first,
then assess GO or ADJUST. For this gate, the owner advanced the closing
date after the sample completed. [Project workflow](MergeLens%20Workflow.md) · [Gate memo](gates/gate-memo.md)

| Decision | Proposed condition |
| --- | --- |
| GO | The minimum sample is met and at least six reproduced cases have a positive label in Setting A. The six-case threshold needs owner approval. |
| ADJUST | The minimum sample is met and Setting A yield is below the approved threshold. The owner decides whether to narrow the question or revise the evaluation. |
| STOP or SWITCH | The minimum sample is unmet at day 21, or setup is still the main activity. The owner decides whether to switch projects. |

## Approval and handoff

Record decisions under MASTER-FULL.md, with an opportunity for the owner to
confirm or overrule them. Inventory preparation reads tracked metadata from
the local dataset commit. Reproduction begins after the applicable dataset
terms and case environment are recorded. Record the analysis-plan freeze
and gate verdict in their designated phases.
