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

The Typer lock verification at `2c78716` ended in `VERIFIED` with 271 default
tests, four live Docker tests, 61 mutation checks, zero skips, a clean
worktree, and no leftover MergeLens containers.
[Verification details](docs/STATUS.md#offline-wheelhouse-and-latest-wsl-verification)

## Phase 0: audit your own earlier work
1. Run git show 8193b1b. It changed code from the accepted manifest step. Explain in docs/decision-log.md what changed, why, and whether any behaviour I approved before changed. If a change widened what the manifest accepts, revert it and ask me.
2. List every safety-critical or correctness-critical line that scripts/verify_all.sh does NOT sabotage-check. Add checks for the missing ones, each confirmed to fail a test when disabled.
3. Fix the pytest warning "Skipping collection of '.hypothesis' directory" (a norecursedirs config issue). Explain the fix in one line.
4. List every test that would still pass if its target code were deleted or returned a constant. Strengthen or delete them.

[Phase 0 mutation inventory and remaining checks](#phase-0-mutation-inventory)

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

## Phase 0 mutation inventory

This inventory addresses [Phase 0 items 2 and 4](#phase-0-audit-your-own-earlier-work).
The first audit used the toy checkout at `72428e9`. This inventory tracks its
regressions and subsequent additions. The table lists every replacement registered in
`MUTATIONS`. The verifier applies each replacement in an isolated snapshot
and requires its named test to fail. The gap table records controls that
lack a dedicated registered replacement, including controls with ordinary
unit, fixture, or live coverage. The final table records how the four confirmed
gaps were closed. [Verifier registry](scripts/verify_all.py#L31)

The 103 entries cover verifier plumbing (18), the sandbox runner (49), the
case manifest (7), rankers (5), toy orchestration (3), metrics (5), stored
inputs (2), the rank command library (3), report export (10), and preflight (1).

### Registered mutations

| Verifier mutation | Code site | Required failing test |
| --- | --- | --- |
| [snapshot link preservation](scripts/verify_all.py#L32) | [`scripts/verify_all.py:351`](scripts/verify_all.py#L351) | [`test_dirty_snapshot_copies_without_following_links`](tests/test_verifier.py#L24) |
| [snapshot source link rejection](scripts/verify_all.py#L36) | [`scripts/verify_all.py:345`](scripts/verify_all.py#L345) | [`test_dirty_snapshot_refuses_linked_source_root`](tests/test_verifier.py#L40) |
| [verifier Docker timeout](scripts/verify_all.py#L39) | [`scripts/verify_all.py:446`](scripts/verify_all.py#L446) | [`test_docker_listing_timeout_still_prints_final_verdict`](tests/test_verifier.py#L150) |
| [network flag](scripts/verify_all.py#L43) | [`mergelens/runner/__init__.py:331`](mergelens/runner/__init__.py#L331) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [local image pull policy](scripts/verify_all.py#L44) | [`mergelens/runner/__init__.py:330`](mergelens/runner/__init__.py#L330) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [memory limit](scripts/verify_all.py#L45) | [`mergelens/runner/__init__.py:331`](mergelens/runner/__init__.py#L331) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [swap limit](scripts/verify_all.py#L46) | [`mergelens/runner/__init__.py:331`](mergelens/runner/__init__.py#L331) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [CPU limit](scripts/verify_all.py#L47) | [`mergelens/runner/__init__.py:331`](mergelens/runner/__init__.py#L331) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [non-root user](scripts/verify_all.py#L48) | [`mergelens/runner/__init__.py:332`](mergelens/runner/__init__.py#L332) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [read-only root](scripts/verify_all.py#L49) | [`mergelens/runner/__init__.py:332`](mergelens/runner/__init__.py#L332) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [read-only mount](scripts/verify_all.py#L50) | [`mergelens/runner/__init__.py:322`](mergelens/runner/__init__.py#L322) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [repository mount recursion](scripts/verify_all.py#L51) | [`mergelens/runner/__init__.py:322`](mergelens/runner/__init__.py#L322) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [input mount recursion](scripts/verify_all.py#L53) | [`mergelens/runner/__init__.py:324`](mergelens/runner/__init__.py#L324) | [`test_inputs_are_bounded_and_mounted_as_private_read_only_copies`](tests/test_runner.py#L311) |
| [private checkout snapshot](scripts/verify_all.py#L55) | [`mergelens/runner/__init__.py:314`](mergelens/runner/__init__.py#L314) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [snapshot byte cap](scripts/verify_all.py#L57) | [`mergelens/runner/__init__.py:184`](mergelens/runner/__init__.py#L184) | [`test_rejects_checkout_over_snapshot_budget[MAX_CHECKOUT_BYTES-byte]`](tests/test_runner.py#L369) |
| [snapshot entry cap](scripts/verify_all.py#L59) | [`mergelens/runner/__init__.py:165`](mergelens/runner/__init__.py#L165) | [`test_rejects_checkout_over_snapshot_budget[MAX_CHECKOUT_ENTRIES-entry]`](tests/test_runner.py#L369) |
| [reject special checkout files](scripts/verify_all.py#L61) | [`mergelens/runner/__init__.py:190`](mergelens/runner/__init__.py#L190) | [`test_socket_inode_is_refused_before_mount`](tests/test_runner.py#L244) |
| [scratch size](scripts/verify_all.py#L64) | [`mergelens/runner/__init__.py:337`](mergelens/runner/__init__.py#L337) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [Docker host environment allowlist](scripts/verify_all.py#L65) | [`mergelens/runner/__init__.py:99`](mergelens/runner/__init__.py#L99) | [`test_docker_client_does_not_inherit_host_configuration`](tests/test_runner.py#L210) |
| [isolated Docker configuration](scripts/verify_all.py#L68) | [`mergelens/runner/__init__.py:102`](mergelens/runner/__init__.py#L102) | [`test_docker_client_does_not_inherit_host_configuration`](tests/test_runner.py#L210) |
| [local Docker endpoint](scripts/verify_all.py#L71) | [`mergelens/runner/__init__.py:95`](mergelens/runner/__init__.py#L95) | [`test_docker_client_refuses_nonlocal_endpoints`](tests/test_runner.py#L237) |
| [drop container capabilities](scripts/verify_all.py#L73) | [`mergelens/runner/__init__.py:332`](mergelens/runner/__init__.py#L332) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [disallow new privileges](scripts/verify_all.py#L74) | [`mergelens/runner/__init__.py:333`](mergelens/runner/__init__.py#L333) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [PID limit](scripts/verify_all.py#L75) | [`mergelens/runner/__init__.py:333`](mergelens/runner/__init__.py#L333) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [extra mount](scripts/verify_all.py#L76) | [`mergelens/runner/__init__.py:337`](mergelens/runner/__init__.py#L337) | [`test_docker_create_limits_and_copies_outputs`](tests/test_runner.py#L82) |
| [allowlist check](scripts/verify_all.py#L78) | [`mergelens/runner/__init__.py:283`](mergelens/runner/__init__.py#L283) | [`test_refuses_disallowed_command_before_docker[command1]`](tests/test_runner.py#L18) |
| [safe artifact names](scripts/verify_all.py#L80) | [`mergelens/runner/__init__.py:295`](mergelens/runner/__init__.py#L295) | [`test_refuses_unsafe_artifact_names`](tests/test_runner.py#L273) |
| [output path isolation](scripts/verify_all.py#L82) | [`mergelens/runner/__init__.py:300`](mergelens/runner/__init__.py#L300) | [`test_rejects_output_inside_repository`](tests/test_runner.py#L283) |
| [unambiguous bind paths](scripts/verify_all.py#L84) | [`mergelens/runner/__init__.py:302`](mergelens/runner/__init__.py#L302) | [`test_rejects_ambiguous_bind_paths`](tests/test_runner.py#L292) |
| [combined Docker capture cap](scripts/verify_all.py#L87) | [`mergelens/runner/__init__.py:125`](mergelens/runner/__init__.py#L125) | [`test_caps_combined_client_capture`](tests/test_runner.py#L302) |
| [bounded input staging](scripts/verify_all.py#L89) | [`mergelens/runner/__init__.py:207`](mergelens/runner/__init__.py#L207) | [`test_inputs_are_bounded_and_mounted_as_private_read_only_copies`](tests/test_runner.py#L311) |
| [cumulative artifact export cap](scripts/verify_all.py#L93) | [`mergelens/runner/__init__.py:411`](mergelens/runner/__init__.py#L411) | [`test_rejects_artifact_over_total_budget`](tests/test_runner.py#L358) |
| [refuse symbolic artifacts](scripts/verify_all.py#L97) | [`mergelens/runner/__init__.py:51`](mergelens/runner/__init__.py#L51) | [`test_artifact_reader_refuses_links[symbolic]`](tests/test_runner.py#L340) |
| [refuse hard-linked artifacts](scripts/verify_all.py#L101) | [`mergelens/runner/__init__.py:56`](mergelens/runner/__init__.py#L56) | [`test_artifact_reader_refuses_links[hard]`](tests/test_runner.py#L340) |
| [operation deadline](scripts/verify_all.py#L103) | [`mergelens/runner/__init__.py:140`](mergelens/runner/__init__.py#L140) | [`test_expired_deadline_does_not_start_container`](tests/test_runner.py#L381) |
| [cleanup daemon failure](scripts/verify_all.py#L105) | [`mergelens/runner/__init__.py:368`](mergelens/runner/__init__.py#L368) | [`test_cleanup_failure_is_reported[daemon busy]`](tests/test_runner.py#L392) |
| [cleanup timeout](scripts/verify_all.py#L107) | [`mergelens/runner/__init__.py:367`](mergelens/runner/__init__.py#L367) | [`test_cleanup_failure_is_reported[timeout]`](tests/test_runner.py#L392) |
| [duplicate case_id check](scripts/verify_all.py#L109) | [`mergelens/bench/manifest.py:138`](mergelens/bench/manifest.py#L138) | [`test_append_keeps_existing_bytes_and_rejects_duplicate_id`](tests/test_manifest.py#L162) |
| [accepted reverse patch success](scripts/verify_all.py#L112) | [`mergelens/bench/manifest.py:77`](mergelens/bench/manifest.py#L77) | [`test_accepted_case_requires_successful_reverse_patch`](tests/test_manifest.py#L83) |
| [duplicate JSON key](scripts/verify_all.py#L115) | [`mergelens/bench/manifest.py:95`](mergelens/bench/manifest.py#L95) | [`test_invalid_line_reports_its_number_and_prevents_append[bad_line5-duplicate JSON key.*case_id]`](tests/test_manifest.py#L209) |
| [duplicate saved case_id](scripts/verify_all.py#L119) | [`mergelens/bench/manifest.py:113`](mergelens/bench/manifest.py#L113) | [`test_duplicate_existing_case_id_reports_its_line_and_rejects_append`](tests/test_manifest.py#L222) |
| [manifest read lock](scripts/verify_all.py#L122) | [`mergelens/bench/manifest.py:124`](mergelens/bench/manifest.py#L124) | [`test_manifest_respects_an_independently_held_file_lock[read]`](tests/test_manifest_locking.py#L27) |
| [manifest shared reader](scripts/verify_all.py#L125) | [`mergelens/bench/manifest.py:124`](mergelens/bench/manifest.py#L124) | [`test_manifest_read_can_share_an_independently_held_lock`](tests/test_manifest_locking.py#L45) |
| [manifest append lock](scripts/verify_all.py#L128) | [`mergelens/bench/manifest.py:135`](mergelens/bench/manifest.py#L135) | [`test_manifest_respects_an_independently_held_file_lock[append]`](tests/test_manifest_locking.py#L27) |
| [leakage guard](scripts/verify_all.py#L131) | [`mergelens/rankers/__init__.py:201`](mergelens/rankers/__init__.py#L201) | [`test_leakage_guard_blocks_changed_outcomes_when_ranking_file_missing`](tests/test_rankers.py#L72) |
| [ranking file hash](scripts/verify_all.py#L133) | [`mergelens/rankers/__init__.py:161`](mergelens/rankers/__init__.py#L161) | [`test_leakage_guard_detects_modified_saved_file`](tests/test_rankers.py#L87) |
| [pre-ranking outcome read](scripts/verify_all.py#L136) | [`mergelens/bench/toy.py:227`](mergelens/bench/toy.py#L227) | [`test_pipeline_seals_fixed_only_features_before_reading_real_outcome_paths`](tests/test_toy_benchmark.py#L124) |
| [APFD formula](scripts/verify_all.py#L139) | [`mergelens/evalkit/__init__.py:27`](mergelens/evalkit/__init__.py#L27) | [`test_apfd_uses_first_positive_position_and_half_test_correction`](tests/test_evalkit.py#L12) |
| [bootstrap interval](scripts/verify_all.py#L142) | [`mergelens/evalkit/__init__.py:116`](mergelens/evalkit/__init__.py#L116) | [`test_bootstrap_interval_uses_percentiles_of_resampled_means`](tests/test_evalkit.py#L72) |
| [tie-break rule](scripts/verify_all.py#L145) | [`mergelens/rankers/__init__.py:86`](mergelens/rankers/__init__.py#L86) | [`test_coverage_ties_break_by_duration_then_identifier`](tests/test_rankers.py#L16) |
| [coverage duration tie-break](scripts/verify_all.py#L148) | [`mergelens/rankers/__init__.py:86`](mergelens/rankers/__init__.py#L86) | [`test_coverage_ties_break_by_duration_then_identifier`](tests/test_rankers.py#L16) |
| [rank coverage provenance](scripts/verify_all.py#L151) | [`mergelens/features/stored.py:114`](mergelens/features/stored.py#L114) | [`test_rank_uses_collection_revision_when_saved_head_moves`](tests/test_rank_command.py#L114) |
| [rank input content hash](scripts/verify_all.py#L154) | [`mergelens/features/stored.py:73`](mergelens/features/stored.py#L73) | [`test_detects_changed_input_bytes`](tests/test_stored_rank_inputs.py#L166) |
| [publish rank input provenance](scripts/verify_all.py#L157) | [`mergelens/bench/toy.py:218`](mergelens/bench/toy.py#L218) | [`test_pipeline_seals_fixed_only_features_before_reading_real_outcome_paths`](tests/test_toy_benchmark.py#L124) |
| [rank permutation](scripts/verify_all.py#L160) | [`mergelens/rank.py:35`](mergelens/rank.py#L35) | [`test_rank_rejects_non_permutation`](tests/test_rank_command.py#L139) |
| [rank deterministic tie-break](scripts/verify_all.py#L163) | [`mergelens/rank.py:40`](mergelens/rank.py#L40) | [`test_toy_rank_matches_snapshot_and_is_byte_deterministic`](tests/test_rank_command.py#L44) |
| [rank explanations](scripts/verify_all.py#L166) | [`mergelens/rank.py:37`](mergelens/rank.py#L37) | [`test_rank_rejects_missing_reasons[reasons0]`](tests/test_rank_command.py#L145) |
| [toy report label](scripts/verify_all.py#L169) | [`mergelens/report/toy.py:18`](mergelens/report/toy.py#L18) | [`test_toy_report_markdown_matches_snapshot`](tests/test_report_command.py#L60) |
| [toy report exact commits](scripts/verify_all.py#L172) | [`mergelens/report/toy.py:105`](mergelens/report/toy.py#L105) | [`test_toy_report_markdown_matches_snapshot`](tests/test_report_command.py#L60) |
| [changed-file tie-break](scripts/verify_all.py#L175) | [`mergelens/rankers/__init__.py:73`](mergelens/rankers/__init__.py#L73) | [`test_changed_file_ties_break_by_identifier`](tests/test_rankers.py#L50) |
| [random average](scripts/verify_all.py#L178) | [`mergelens/bench/toy.py:244`](mergelens/bench/toy.py#L244) | [`test_toy_pipeline_persists_rankings_before_changed_run_and_reports`](tests/test_toy_benchmark.py#L96) |
| [Recall@0 cutoff](scripts/verify_all.py#L181) | [`mergelens/evalkit/__init__.py:58`](mergelens/evalkit/__init__.py#L58) | [`test_recall_at_zero_counts_no_tests`](tests/test_evalkit.py#L95) |
| [bootstrap lower endpoint](scripts/verify_all.py#L184) | [`mergelens/evalkit/__init__.py:115`](mergelens/evalkit/__init__.py#L115) | [`test_bootstrap_lower_endpoint_uses_resampled_means`](tests/test_evalkit.py#L102) |
| [large-sample Wilcoxon](scripts/verify_all.py#L187) | [`mergelens/evalkit/__init__.py:164`](mergelens/evalkit/__init__.py#L164) | [`test_paired_wilcoxon_uses_corrected_normal_approximation_above_fifty_pairs`](tests/test_evalkit.py#L107) |
| [preflight TCP timeout](scripts/verify_all.py#L190) | [`scripts/preflight.py:62`](scripts/preflight.py#L62) | [`test_preflight_sets_three_second_timeout_before_connect`](tests/test_preflight.py#L107) |
| [pytest skip check](scripts/verify_all.py#L193) | [`scripts/verify_all.py:334`](scripts/verify_all.py#L334) | [`test_verifier_rejects_pytest_skips[sandbox]`](tests/test_verifier.py#L176) |
| [unreadable JUnit report](scripts/verify_all.py#L196) | [`scripts/verify_all.py:328`](scripts/verify_all.py#L328) | [`test_verifier_rejects_missing_or_invalid_junit[missing-default]`](tests/test_verifier.py#L290) |
| [invalid JUnit report structure](scripts/verify_all.py#L200) | [`scripts/verify_all.py:330`](scripts/verify_all.py#L330) | [`test_verifier_rejects_missing_or_invalid_junit[wrong-root-sandbox]`](tests/test_verifier.py#L290) |
| [nonzero pytest suite exit](scripts/verify_all.py#L203) | [`scripts/verify_all.py:323`](scripts/verify_all.py#L323) | [`test_verifier_rejects_nonzero_suite_exit[sandbox]`](tests/test_verifier.py#L299) |
| [leftover container verdict](scripts/verify_all.py#L206) | [`scripts/verify_all.py:449`](scripts/verify_all.py#L449) | [`test_verifier_rejects_leftover_containers`](tests/test_verifier.py#L307) |
| [dirty Git verdict](scripts/verify_all.py#L210) | [`scripts/verify_all.py:451`](scripts/verify_all.py#L451) | [`test_verifier_rejects_dirty_git_status`](tests/test_verifier.py#L316) |
| [temporary directory cleanup verdict](scripts/verify_all.py#L214) | [`scripts/verify_all.py:442`](scripts/verify_all.py#L442) | [`test_verifier_rejects_temporary_directory_cleanup_error`](tests/test_verifier.py#L325) |
| [initial Git status failure verdict](scripts/verify_all.py#L218) | [`scripts/verify_all.py:405`](scripts/verify_all.py#L405) | [`test_verifier_rejects_failed_git_status[initial]`](tests/test_verifier.py#L350) |
| [final Git status failure verdict](scripts/verify_all.py#L221) | [`scripts/verify_all.py:451`](scripts/verify_all.py#L451) | [`test_verifier_rejects_failed_git_status[final]`](tests/test_verifier.py#L350) |
| [clean snapshot archive filter](scripts/verify_all.py#L225) | [scripts/verify_all.py:361](scripts/verify_all.py#L361) | [test_clean_snapshot_uses_data_filter](tests/test_verifier.py#L66) |
| [snapshot nested link rejection](scripts/verify_all.py#L229) | [scripts/verify_all.py:364](scripts/verify_all.py#L364) | [test_dirty_snapshot_refuses_nested_links](tests/test_verifier.py#L53) |
| [mutation site count](scripts/verify_all.py#L232) | [scripts/verify_all.py:373](scripts/verify_all.py#L373) | [test_mutation_requires_single_site[ambiguous]](tests/test_verifier.py#L100) |
| [mutation file restoration](scripts/verify_all.py#L235) | [scripts/verify_all.py:379](scripts/verify_all.py#L379) | [test_mutation_restores_file_when_pytest_raises](tests/test_verifier.py#L109) |
| [mutation target failure identity](scripts/verify_all.py#L238) | [scripts/verify_all.py:384](scripts/verify_all.py#L384) | [test_mutation_requires_intended_test_failure[prefix]](tests/test_verifier.py#L133) |
| [mutation pytest exit status](scripts/verify_all.py#L241) | [scripts/verify_all.py:382](scripts/verify_all.py#L382) | [test_mutation_requires_intended_test_failure[unexpected-exit]](tests/test_verifier.py#L133) |
| [runner argument type](scripts/verify_all.py#L244) | [mergelens/runner/__init__.py:282](mergelens/runner/__init__.py#L282) | [test_rejects_invalid_runner_options_before_staging[non-string]](tests/test_runner.py#L44) |
| [runner argument NUL rejection](scripts/verify_all.py#L246) | [mergelens/runner/__init__.py:282](mergelens/runner/__init__.py#L282) | [test_rejects_invalid_runner_options_before_staging[nul]](tests/test_runner.py#L44) |
| [runner Python invocation form](scripts/verify_all.py#L248) | [mergelens/runner/__init__.py:284](mergelens/runner/__init__.py#L284) | [test_rejects_invalid_runner_options_before_staging[python-form]](tests/test_runner.py#L44) |
| [runner positive timeout](scripts/verify_all.py#L251) | [mergelens/runner/__init__.py:288](mergelens/runner/__init__.py#L288) | [test_rejects_invalid_runner_options_before_staging[zero-timeout]](tests/test_runner.py#L44) |
| [runner maximum timeout](scripts/verify_all.py#L253) | [mergelens/runner/__init__.py:288](mergelens/runner/__init__.py#L288) | [test_rejects_invalid_runner_options_before_staging[excess-timeout]](tests/test_runner.py#L44) |
| [runner image validation](scripts/verify_all.py#L255) | [mergelens/runner/__init__.py:290](mergelens/runner/__init__.py#L290) | [test_rejects_invalid_runner_options_before_staging[image]](tests/test_runner.py#L44) |
| [runner duplicate artifact names](scripts/verify_all.py#L257) | [mergelens/runner/__init__.py:294](mergelens/runner/__init__.py#L294) | [test_rejects_invalid_runner_options_before_staging[input-artifact-collision]](tests/test_runner.py#L44) |
| [scratch inode cap](scripts/verify_all.py#L259) | [mergelens/runner/__init__.py:337](mergelens/runner/__init__.py#L337) | [test_docker_create_limits_and_copies_outputs](tests/test_runner.py#L82) |
| [scratch execution restriction](scripts/verify_all.py#L260) | [mergelens/runner/__init__.py:337](mergelens/runner/__init__.py#L337) | [test_docker_create_limits_and_copies_outputs](tests/test_runner.py#L82) |
| [Docker log file size](scripts/verify_all.py#L261) | [mergelens/runner/__init__.py:334](mergelens/runner/__init__.py#L334) | [test_docker_create_limits_and_copies_outputs](tests/test_runner.py#L82) |
| [Docker log rotation count](scripts/verify_all.py#L262) | [mergelens/runner/__init__.py:334](mergelens/runner/__init__.py#L334) | [test_docker_create_limits_and_copies_outputs](tests/test_runner.py#L82) |
| [explicit Docker environment](scripts/verify_all.py#L263) | [mergelens/runner/__init__.py:339](mergelens/runner/__init__.py#L339) | [test_docker_create_limits_and_copies_outputs](tests/test_runner.py#L82) |
| [cleanup after create attempt](scripts/verify_all.py#L264) | [mergelens/runner/__init__.py:328](mergelens/runner/__init__.py#L328) | [test_timed_out_create_attempts_exact_cleanup[removed]](tests/test_runner.py#L136) |
| [Docker volume cleanup](scripts/verify_all.py#L267) | [mergelens/runner/__init__.py:365](mergelens/runner/__init__.py#L365) | [test_timed_out_create_attempts_exact_cleanup[removed]](tests/test_runner.py#L136) |
| [cleanup when container already absent](scripts/verify_all.py#L269) | [mergelens/runner/__init__.py:368](mergelens/runner/__init__.py#L368) | [test_timed_out_create_attempts_exact_cleanup[already-absent]](tests/test_runner.py#L136) |
| [toy report dataset label validation](scripts/verify_all.py#L272) | [mergelens/report/toy.py:183](mergelens/report/toy.py#L183) | [test_report_rejects_mismatched_archive_metadata[dataset-label]](tests/test_report_command.py#L149) |
| [toy report source run identity](scripts/verify_all.py#L275) | [mergelens/report/toy.py:185](mergelens/report/toy.py#L185) | [test_report_rejects_mismatched_archive_metadata[run-id]](tests/test_report_command.py#L149) |
| [toy report source commit validation](scripts/verify_all.py#L278) | [mergelens/report/toy.py:186](mergelens/report/toy.py#L186) | [test_report_rejects_mismatched_benchmark_commit](tests/test_report_command.py#L130) |
| [toy report Markdown head commit](scripts/verify_all.py#L281) | [mergelens/report/toy.py:105](mergelens/report/toy.py#L105) | [test_toy_report_markdown_matches_snapshot](tests/test_report_command.py#L60) |
| [toy report JSON label](scripts/verify_all.py#L284) | [mergelens/report/toy.py:149](mergelens/report/toy.py#L149) | [test_toy_report_json_schema](tests/test_report_command.py#L66) |
| [toy report exclusive destination](scripts/verify_all.py#L287) | [mergelens/report/toy.py:197](mergelens/report/toy.py#L197) | [test_regenerating_a_report_uses_a_new_run_id](tests/test_report_command.py#L105) |
| [toy report strict UTF-8](scripts/verify_all.py#L290) | [mergelens/report/toy.py:148](mergelens/report/toy.py#L148) | [test_report_rejects_invalid_text_before_writing](tests/test_report_command.py#L161) |
| [toy report partial write rollback](scripts/verify_all.py#L293) | [mergelens/report/toy.py:163](mergelens/report/toy.py#L163) | [test_report_removes_partial_export_after_write_error](tests/test_report_command.py#L173) |

The verdict regressions cover missing, malformed, and structurally invalid
JUnit reports and nonzero exits in both suites. They also check that leftover
containers and a dirty final Git status each produce `NOT VERIFIED`.
Temporary-directory cleanup errors and failures of either `git status`
invocation also produce `NOT VERIFIED`. An initial Git error is recorded
even when the final status check succeeds.

The snapshot regressions check the clean Git archive's data filter and reject
nested links. The mutation regressions require a single replacement site,
restore the exact file bytes after a pytest error, and require exit status 1
with the intended test in the failure summary. A similarly named test cannot
satisfy the failure check. A selector for an entire parametrized function can
match one of its cases.

### Uncovered or partially covered checks

Each row identifies coverage still missing from the registered mutations.
Where a focused assertion is also missing, the evidence column says so.

| Area | Remaining check | Current evidence |
| --- | --- | --- |
| Isolated Docker setup | Check Unix socket string edge cases and read-only input staging independently. | There are dedicated checks for the exact container environment, scratch restrictions and inode cap, and Docker log size and rotation. |
| Report export | Independently check completion marker enforcement and the JSON report's rendered commits. | Behavior checks cover both. The verifier checks source run and commit, Markdown case commits, dataset and JSON labels, destination exclusivity, and output rollback. |
| Checkout staging | Verify descriptor-based entry identity, rejection of a changed root, and symlink handling during the copy. | Snapshot isolation, special files, and byte and entry limits are mutated. [Checkout copy](mergelens/runner/__init__.py#L145) has no focused regression for changes during staging. |
| Docker lifecycle | Check failed image lookup or create, startup classification, inspection errors and invalid state, OOM handling, and artifact suppression on unsuccessful runs. | [Runner status tests](tests/test_runner.py#L161) and [live timeout and OOM tests](tests/test_runner.py#L430) cover behavior. [Lifecycle transitions](mergelens/runner/__init__.py#L344) have no separate mutations for those branches. |
| Artifact I/O | Check the in-container read limit, regular-file validation, invalid exported data, and preservation of the destination on export failure. | Name/path rules, link rejection, and aggregate limits are mutated. [Export helper](mergelens/runner/__init__.py#L42) and [host decoder](mergelens/runner/__init__.py#L396) lack dedicated replacements for these neighboring checks. |
| Case manifest schema | Validate status and exclusion reasons, nonempty identity fields, strict scalar types, line diagnostics for malformed rows, and preservation of existing bytes on a failed append. | [Manifest behavior tests](tests/test_manifest.py#L59) exercise these cases. Registered checks target accepted reverse-patch success, duplicates, and lock modes. |
| Other saved records | Verify compound-key validation, strict JSONL parsing, parallel rank columns, append ordering, and file locks for test, feature, rank, and run records. | [Record tests](tests/test_records.py#L8) exercise schema and append cases. [Record storage](mergelens/bench/records.py#L177) has no dedicated mutations. |
| Reverse patch and Git revision analysis | Check path confinement, unchanged source checkouts, failure cleanup, committed-base coordinates, and the Git subprocess restrictions that keep reads local. | [Reproduction tests](tests/test_reproduce.py#L16), [patch analysis tests](tests/test_analysis.py#L9), and [revision tests](tests/test_revision_analysis.py#L56) cover these behaviors without dedicated mutations. |
| Collection and coverage | Check malformed or mismatched test observations, duration and outcome validation, exact node IDs, and filtering of coverage paths and contexts. | [Collection test](tests/test_collection.py#L8) exercises the positive join and [stored-input test](tests/test_stored_rank_inputs.py#L132) exercises invalid coverage. [Observation parsing](mergelens/bench/collection.py#L49) and [coverage context filtering](mergelens/bench/collection.py#L132) lack dedicated registered replacements. |
| Stability and labels | Check the three-run classifications, Setting A eligibility, fixed duration calibration, overlay safety, and completeness of reversed outcomes. | [Labelling tests](tests/test_labelling.py#L27) cover representative behavior. [Outcome rejection](mergelens/bench/labelling.py#L88) and the other labelling guards have no dedicated mutations. |
| Ranking receipt and sequencing | Verify required files and settings, run and case identity, path canonicalization, semantic agreement among rankings and permutations, and persistence before outcomes. | Guard failure, content hash, and early outcome read are mutated. [Receipt tests](tests/test_rankers.py#L72) cover missing or changed files and unrelated receipts. The [individual receipt checks](mergelens/rankers/__init__.py#L154) lack dedicated replacements. |
| Stored inputs and CLI | Check provenance shape, duplicate keys, missing files, path links, exclusive publication, actual CLI dispatch, and error exit codes. | Base, content hashes, provenance publication, permutation, ID ties, and reasons are mutated. [Stored-input tests](tests/test_stored_rank_inputs.py#L140) and [real Typer smoke tests](tests/test_rank_command.py#L168) cover behavior without mutations for those remaining cases. |
| Baseline scores and repeatability | Independently check feature values, fixed-data inputs, score direction, and deterministic seed behavior for the baseline rankers. | [Ranker tests](tests/test_rankers.py#L16) exercise representative scores and reproducibility. The registered tests perturb ties and the number of random orders averaged. |
| Metric definitions and statistics | Check the remaining Recall@K boundaries, time-budget inclusion, undefined cases, interval interpolation, and the small-sample exact signed-rank calculation. | [Metric tests](tests/test_evalkit.py#L19) exercise these behaviors. APFD, Recall@0, both bootstrap endpoints, and the large-sample Wilcoxon calculation have dedicated mutations. |
| Preflight | Verify exact resource-threshold boundaries, offline interpreter handling, the single connection count, and host versus Docker Desktop disk reporting. | [Preflight behavior tests](tests/test_preflight.py#L70) exercise healthy and failing probes, connection count, and platform-specific disk reporting. The three-second timeout has a dedicated mutation. |
| Toy adapter | Check accepted and excluded manifest rows, actual observed counts, reverse-patch identity, and adapter use by the pipeline. | [Adapter tests](tests/test_dataset_adapter.py#L12) and the [live toy pipeline](tests/test_toy_benchmark.py#L207) exercise behavior. No adapter mutations are registered. |

### Confirmed test gaps now covered

The four faults below survived the earlier audit's focused suites. With the
new regressions, all 16 focused metric and preflight tests passed, and the
verifier caught each of the four faulty replacements. The preflight test
uses a fake socket.

| Former gap | Regression check |
| --- | --- |
| Recall@0 | A failing test ranked first contributes zero recall at a cutoff of zero. The separate time-budget recall still counts it. [Test](tests/test_evalkit.py#L95) |
| Bootstrap lower endpoint | An asymmetric case distribution gives a lower confidence endpoint above the minimum input value. [Test](tests/test_evalkit.py#L102) |
| Large-sample Wilcoxon | A 51-pair tied example checks the statistic and two-sided p-value against a continuity-corrected normal distribution. [Test](tests/test_evalkit.py#L107) |
| Preflight TCP timeout | The fake socket records the timeout at connection time and requires exactly one connection with a three-second timeout. [Test](tests/test_preflight.py#L107) |

The remaining checks listed above are follow-ups for the toy repository.
