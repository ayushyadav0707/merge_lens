# MergeLens phase 2: audit, rank command, report writer, real-case readiness

Read all four docs in docs/, docs/decision-log.md, docs/STATUS.md, docs/BLOCKERS.md (if it exists) and docs/next-steps-real-cases.md before acting. When a table or formula in an .md file looks garbled, check the matching .pdf. This file overrides anything else.

## State
Toy milestone (steps 2 to 8) is committed and verified by scripts/verify_all.sh. Work only on the toy repository under tests/fixtures/ and local machine information. Do not touch FastAPI, Scrapy, BugsInPy, PyBugHive, or any dataset, and download nothing. The "MergeLens v3.0 project brief" is NOT in this repo. Never look for it, recreate it, or guess its contents.

Commit `2c78716` pins Typer 0.27.0 in `pyproject.toml` and `uv.lock`. Offline
setup requires the local wheelhouse at `.uv-cache/typer-wheelhouse-0.27.0/`
relative to the repository root. Git ignores the wheelhouse, so make the
locked wheels and build backend available there before bootstrapping a fresh
checkout. `uv lock --offline --check` passed, and both `rank` and `report` CLI
smoke tests passed in a fresh WSL environment.

The WSL verifier ended in `VERIFIED` with 271 default tests, four live Docker
tests, 61 mutation checks, zero skips, a clean worktree, and no leftover
MergeLens containers. [Verification details](docs/STATUS.md#offline-wheelhouse-and-latest-wsl-verification)

## Phase 0: audit your own earlier work
1. Run git show 8193b1b. It changed code from the accepted manifest step. Explain in docs/decision-log.md what changed, why, and whether any behaviour I approved before changed. If a change widened what the manifest accepts, revert it and ask me.
2. List every safety-critical or correctness-critical line that scripts/verify_all.sh does NOT sabotage-check. Add checks for the missing ones, each confirmed to fail a test when disabled.
3. Fix the pytest warning "Skipping collection of '.hypothesis' directory" (a norecursedirs config issue). Explain the fix in one line.
4. List every test that would still pass if its target code were deleted or returned a constant. Strengthen or delete them.

## Phase 1: rank command (PRD FR1 and FR2)
Build mergelens rank with Typer on top of library functions (libraries never print or prompt; the CLI only formats). Inputs: repository path, base revision, head revision, ranker name, output format. It follows Architecture section 5, rank command:
- Diff analysis describes the change from base to head.
- Features come only from coverage and history ALREADY STORED for the repository. The command never runs tests and never reads outcomes.
- The chosen ranker orders the tests and attaches reasons.
- Every collected test appears exactly once. Identical input gives byte-identical output. Ties break by test identifier.
- Every ranked test shows at least one reason (coverage overlap, path match). No reason uses data unavailable at ranking time. A test with no signal gets an honest reason, for example "no overlap with changed lines", never an invented one.
- The output states that no test is skipped, selected tests are advisory, and unselected tests are not marked safe.
- Exit codes and error messages: a missing stored coverage file, an unknown revision or an empty test list gives a clear error, never a silent empty ranking.
Tests first, including: permutation property test (Hypothesis), determinism, reasons present, a leakage test (the same ranking when the outcome folder is missing or unreadable), and CLI tests with Typer's CliRunner.

## Phase 2: report writer (PRD FR10)
mergelens report writes Markdown and JSON for a run id: exact commits analysed (MergeLens commit, base, head, case commits), the evaluation setting, ranker names, metric table with confidence intervals, exclusions with reasons, limitations, and the provisional status of Recall@K, recall at time budget, time to first failure and missed-failure rate. Everything from the toy benchmark carries the label TOY DATA in the title, in every table caption and in the JSON. Golden-snapshot test for the Markdown, schema test for the JSON. Output is append-only: a rerun makes a new run id.

## Phase 3: real-case readiness (prepare only, run nothing real)
1. scripts/preflight.sh: print Docker version and whether the daemon is reachable, CPU count, RAM, free disk on the repo filesystem and on Docker's data root, Python versions uv can provide, and whether outbound network works (one connection attempt, no download). End with READY or NOT READY and the reasons. Thresholds are in docs/decision-log.md with reasons, never silently chosen.
2. Dataset adapter interface from the Architecture extension points: an adapter turns a dataset case into a CaseRecord plus a reverse patch. Implement it with a toy adapter only. Document what a BugsInPy adapter must provide, and mark every format assumption as UNVERIFIED.
3. Rewrite docs/next-steps-real-cases.md as a checklist I can follow: what I must decide (the brief's contents or a substitute, dataset, case ids, third project), what needs network and when (image build only), per-case install timebox and exclusion procedure, expected disk and time cost per case measured from the toy run, and a day-by-day plan for the 21-day gate from the Workflow doc.

## Rules
- Tests first for every phase: commit failing tests ("Add X tests (failing)"), run them red, implement, run green.
- Small commits whose messages say why. Never push, never change git config, never rewrite history, never edit .gitignore.
- Docker only through mergelens/runner. Never use --privileged, never mount the Docker socket, never pass host env or tokens into a container.
- Rankers never read outcomes from the changed state. Fixed seeds everywhere. Results append-only.
- Where the docs leave a decision open, choose the most conservative option, log it in docs/decision-log.md (date, evidence, alternatives, what would change it), and keep going.
- Two failed attempts at the same problem: stop looping, record it in docs/BLOCKERS.md, continue with what is possible.
- After each phase update docs/STATUS.md and commit, so work can resume if the session ends.

## Extend scripts/verify_all.sh
Add sabotage checks for: the permutation guarantee in rank, the deterministic tie-break in rank, the rule that every ranked test has a reason, the TOY DATA label in the report, and the exact-commits section of the report. Add a CLI smoke test that runs rank end to end on a toy case in a temporary directory and compares the output to a stored snapshot. The script must still print one final line, VERIFIED or NOT VERIFIED, leave the tree clean, and leave no containers.

## Hard stops (stop immediately and ask)
Anything needing the v3.0 brief; anything touching a real repository, dataset or network download; freezing the analysis plan, the gate memo, choosing projects; the ML ranker, mutation pipeline or agent layer (all out of scope); any sudo command or write outside this repo.

## Final deliverables
1. Phases 0 to 3 committed with tests.
2. scripts/verify_all.sh output pasted verbatim, ending in VERIFIED.
3. Updated docs/STATUS.md (what exists, how to run everything, known weaknesses, open questions) and docs/next-steps-real-cases.md.
4. Final reply: files created, commit list, the VERIFIED line, the answer to Phase 0 item 1, every uncertainty. Do not start any real-project work.
