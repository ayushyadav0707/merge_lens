"""Run suites, isolated one-line mutations, and post-run cleanup checks."""

import io
import os
import shutil
import subprocess
import sys
import tarfile
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from mergelens.runner import SandboxError, SandboxRunner

ROOT = Path(__file__).resolve().parents[1]
RUNNER = "mergelens/runner/__init__.py"
CASE = "mergelens/bench/case.py"
RUNNER_TEST = "tests/test_runner.py::test_docker_create_limits_and_copies_outputs"
GIT = ["git", "--no-optional-locks", "--git-dir=.git", "--work-tree=."]


@dataclass(frozen=True)
class Mutation:
    name: str
    file: str
    original: str
    replacement: str
    test: str


MUTATIONS = (
    Mutation("snapshot link preservation", "scripts/verify_all.py",
             "\n                ROOT / name, destination / name, symlinks=True,\n",
             "\n                ROOT / name, destination / name, symlinks=False,\n",
             "tests/test_verifier.py::test_dirty_snapshot_copies_without_following_links"),
    Mutation("snapshot source link rejection", "scripts/verify_all.py",
             "\n            if (ROOT / name).is_symlink():\n", "\n            if False:\n",
             "tests/test_verifier.py::test_dirty_snapshot_refuses_linked_source_root"),
    Mutation("verifier Docker timeout", "scripts/verify_all.py",
             "\n    except (SandboxError, subprocess.TimeoutExpired) as error:\n",
             "\n    except SandboxError as error:\n",
             "tests/test_verifier.py::test_docker_listing_timeout_still_prints_final_verdict"),
    Mutation("network flag", RUNNER, '"--network", "none"', '"--network", "bridge"', RUNNER_TEST),
    Mutation("local image pull policy", RUNNER, '"--pull", "never"', '"--pull", "missing"', RUNNER_TEST),
    Mutation("memory limit", RUNNER, '"--memory", "4g"', '"--memory", "8g"', RUNNER_TEST),
    Mutation("swap limit", RUNNER, '"--memory-swap", "4g"', '"--memory-swap", "8g"', RUNNER_TEST),
    Mutation("CPU limit", RUNNER, '"--cpus", "2"', '"--cpus", "3"', RUNNER_TEST),
    Mutation("non-root user", RUNNER, '"--user", "10001:10001"', '"--user", "0:0"', RUNNER_TEST),
    Mutation("read-only root", RUNNER, '"--read-only",', "", RUNNER_TEST),
    Mutation("read-only mount", RUNNER, 'dst=/repo,readonly,bind-recursive=disabled"', 'dst=/repo,bind-recursive=disabled"', RUNNER_TEST),
    Mutation("repository mount recursion", RUNNER, 'dst=/repo,readonly,bind-recursive=disabled"',
             'dst=/repo,readonly"', RUNNER_TEST),
    Mutation("input mount recursion", RUNNER, 'dst=/inputs,readonly,bind-recursive=disabled"',
             'dst=/inputs,readonly"', "tests/test_runner.py::test_inputs_are_bounded_and_mounted_as_private_read_only_copies"),
    Mutation("private checkout snapshot", RUNNER, "self._run_container(command, checkout,",
             "self._run_container(command, repository,", RUNNER_TEST),
    Mutation("snapshot byte cap", RUNNER, "if len(chunk) > bytes_left:", "if False:",
             "tests/test_runner.py::test_rejects_checkout_over_snapshot_budget[MAX_CHECKOUT_BYTES-byte]"),
    Mutation("snapshot entry cap", RUNNER, "if entries_left == 0:", "if False:",
             "tests/test_runner.py::test_rejects_checkout_over_snapshot_budget[MAX_CHECKOUT_ENTRIES-entry]"),
    Mutation("reject special checkout files", RUNNER,
             'raise SandboxError(f"repository contains a special file: {target.relative_to(destination)}")',
             "pass", "tests/test_runner.py::test_socket_inode_is_refused_before_mount"),
    Mutation("scratch size", RUNNER, "size={SCRATCH_BYTES},nr_inodes=4096", "size=134217728,nr_inodes=4096", RUNNER_TEST),
    Mutation("Docker host environment allowlist", RUNNER,
             'env = {name: os.environ[name] for name in ("PATH", "SYSTEMROOT") if name in os.environ}',
             "env = os.environ.copy()", "tests/test_runner.py::test_docker_client_does_not_inherit_host_configuration"),
    Mutation("isolated Docker configuration", RUNNER, "env.update(DOCKER_CONFIG=config, DOCKER_HOST=host)",
             'env.update(DOCKER_CONFIG=os.environ.get("DOCKER_CONFIG", config), DOCKER_HOST=host)',
             "tests/test_runner.py::test_docker_client_does_not_inherit_host_configuration"),
    Mutation("local Docker endpoint", RUNNER, 'not host.startswith("unix:///")', "False",
             "tests/test_runner.py::test_docker_client_refuses_nonlocal_endpoints"),
    Mutation("drop container capabilities", RUNNER, '"--cap-drop", "ALL",', "", RUNNER_TEST),
    Mutation("disallow new privileges", RUNNER, '"--security-opt", "no-new-privileges",', "", RUNNER_TEST),
    Mutation("PID limit", RUNNER, '"--pids-limit", "256",', '"--pids-limit", "512",', RUNNER_TEST),
    Mutation("extra mount", RUNNER,
             '"--tmpfs", f"/scratch:', '"--tmpfs", "/probe", "--tmpfs", f"/scratch:', RUNNER_TEST),
    Mutation("allowlist check", RUNNER, "or command[0] not in _ALLOWLIST", "or False",
             "tests/test_runner.py::test_refuses_disallowed_command_before_docker[command1]"),
    Mutation("safe artifact names", RUNNER, 'not _ARTIFACT.fullmatch(name) or name in {".", ".."}',
             "False", "tests/test_runner.py::test_refuses_unsafe_artifact_names"),
    Mutation("output path isolation", RUNNER, "or output_dir.is_relative_to(repository)", "",
             "tests/test_runner.py::test_rejects_output_inside_repository"),
    Mutation("unambiguous bind paths", RUNNER,
             """if any(char in str(path) for path in (repository, output_dir) for char in (",", '"')):""",
             "if False:", "tests/test_runner.py::test_rejects_ambiguous_bind_paths"),
    Mutation("combined Docker capture cap", RUNNER, "if len(chunk) > remaining_bytes:", "if False:",
             "tests/test_runner.py::test_caps_combined_client_capture"),
    Mutation("bounded input staging", RUNNER,
             'if len(contents) > remaining:\n            raise SandboxError("sandbox inputs exceed',
             'if False:\n            raise SandboxError("sandbox inputs exceed',
             "tests/test_runner.py::test_inputs_are_bounded_and_mounted_as_private_read_only_copies"),
    Mutation("cumulative artifact export cap", RUNNER,
             "if len(contents) > remaining:\n                    raise SandboxError(f\"artifact",
             "if False:\n                    raise SandboxError(f\"artifact",
             "tests/test_runner.py::test_rejects_artifact_over_total_budget"),
    Mutation("refuse symbolic artifacts", RUNNER,
             "fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)",
             "fd = os.open(name, os.O_RDONLY | os.O_NONBLOCK)",
             "tests/test_runner.py::test_artifact_reader_refuses_links[symbolic]"),
    Mutation("refuse hard-linked artifacts", RUNNER, "or metadata.st_nlink != 1", "",
             "tests/test_runner.py::test_artifact_reader_refuses_links[hard]"),
    Mutation("operation deadline", RUNNER, "if remaining <= 0:", "if False:",
             "tests/test_runner.py::test_expired_deadline_does_not_start_container"),
    Mutation("cleanup daemon failure", RUNNER, 'if cleanup.returncode and "No such container" not in cleanup.stderr:',
             "if False:", "tests/test_runner.py::test_cleanup_failure_is_reported[daemon busy]"),
    Mutation("cleanup timeout", RUNNER, 'raise SandboxError(f"Docker cleanup timed out for {name}") from error',
             "raise", "tests/test_runner.py::test_cleanup_failure_is_reported[timeout]"),
    Mutation("duplicate case_id check", "mergelens/bench/manifest.py",
             "if existing.case_id == case.case_id:", "if False:",
             "tests/test_manifest.py::test_append_keeps_existing_bytes_and_rejects_duplicate_id"),
    Mutation("accepted reverse patch success", "mergelens/bench/manifest.py",
             "if not excluded and self.reverse_patch_applies is False:", "if False:",
             "tests/test_manifest.py::test_accepted_case_requires_successful_reverse_patch"),
    Mutation("duplicate JSON key", "mergelens/bench/manifest.py",
             "if key in fields:", "if False:",
             "tests/test_manifest.py::test_invalid_line_reports_its_number_and_prevents_append"
             "[bad_line5-duplicate JSON key.*case_id]"),
    Mutation("duplicate saved case_id", "mergelens/bench/manifest.py",
             "if record.case_id in seen_case_ids:", "if False:",
             "tests/test_manifest.py::test_duplicate_existing_case_id_reports_its_line_and_rejects_append"),
    Mutation("manifest read lock", "mergelens/bench/manifest.py",
             "flock(manifest.fileno(), LOCK_SH)", "pass",
             "tests/test_manifest_locking.py::test_manifest_respects_an_independently_held_file_lock[read]"),
    Mutation("manifest shared reader", "mergelens/bench/manifest.py",
             "flock(manifest.fileno(), LOCK_SH)", "flock(manifest.fileno(), LOCK_EX)",
             "tests/test_manifest_locking.py::test_manifest_read_can_share_an_independently_held_lock"),
    Mutation("manifest append lock", "mergelens/bench/manifest.py",
             "flock(manifest.fileno(), LOCK_EX)", "pass",
             "tests/test_manifest_locking.py::test_manifest_respects_an_independently_held_file_lock[append]"),
    Mutation("leakage guard", "mergelens/rankers/__init__.py",
             "if not ready:", "if False:", "tests/test_rankers.py::test_leakage_guard_blocks_changed_outcomes_when_ranking_file_missing"),
    Mutation("ranking file hash", "mergelens/rankers/__init__.py",
             " or _digest(path) != digest", "",
             "tests/test_rankers.py::test_leakage_guard_detects_modified_saved_file"),
    Mutation("pre-ranking outcome read", CASE,
             '        receipt = save_rankings(', '        (directory / "labels.json").read_bytes()\n        receipt = save_rankings(',
             "tests/test_toy_benchmark.py::test_pipeline_seals_fixed_only_features_before_reading_real_outcome_paths"),
    Mutation("Setting A buggy revision", CASE,
             "fixed_runs, case.fixed, case.buggy_reference", "fixed_runs, case.fixed, reversed_source",
             "tests/test_toy_benchmark.py::test_source_only_reverse_uses_buggy_revision_for_setting_a"),
    Mutation("pinned snapshot contents", "mergelens/analysis/revisions.py",
             "if observed != expected:", "if False:",
             "tests/test_toy_benchmark.py::test_pinned_snapshots_are_checked_before_sandbox[changed-toy0.py]"),
    Mutation("reverse patch result matches buggy revision", CASE,
             "preserved = verify_snapshot(reversed_source, buggy_files, alternates=fixed_tests)", "preserved = []",
             "tests/test_toy_benchmark.py::test_successful_apply_cannot_substitute_a_different_bug"),
    Mutation("frozen reproduction patch", CASE,
             "reproduce(case.fixed, patch, reversed_source)", "reproduce(case.fixed, case.patch, reversed_source)",
             "tests/test_toy_benchmark.py::test_case_applies_and_hashes_the_patch_captured_before_the_run"),
    Mutation("staged pilot required test collection", CASE,
             'if missing:\n                raise CollectionError("suite unstable", f"Fixed suite',
             'if False:\n                raise CollectionError("suite unstable", f"Fixed suite',
             "tests/test_toy_benchmark.py::test_staged_pilot_requires_the_regression_module_in_fixed_collection"),
    Mutation("analysis changed file exclusion", "mergelens/analysis/__init__.py",
             "if changed_fixtures:", "if False:",
             "tests/test_analysis.py::test_reverse_analysis_rejects_excluding_a_changed_file"),
    Mutation("analysis fixture provenance", "mergelens/analysis/revisions.py",
             'if not path.endswith(".py") or path not in base_files or base_files[path] != head_files.get(path):',
             "if False:",
             "tests/test_toy_benchmark.py::test_staged_analysis_fixtures_must_be_tracked_and_unchanged"),
    Mutation("snapshot symbolic link containment", "mergelens/analysis/revisions.py",
             "if not stays_inside:", "if False:",
             "tests/test_revision_analysis.py::test_snapshot_verifies_only_the_pinned_repository_relative_link"),
    Mutation("staged pilot exact image", "mergelens/bench/pilot.py",
             'if not isinstance(image, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", image):',
             "if False:",
             "tests/test_toy_benchmark.py::test_staged_pilot_refuses_invalid_environment_or_output_before_running"
             "[image-exact local image ID]"),
    Mutation("staged pilot lockfile hash", "mergelens/bench/pilot.py",
             "if sha256(lockfile.read_bytes()).hexdigest() != identity.lockfile_hash:",
             "if False:",
             "tests/test_toy_benchmark.py::test_staged_pilot_refuses_invalid_environment_or_output_before_running"
             "[lock-lockfile hash]"),
    Mutation("frozen analysis plan binding", "mergelens/bench/plan.py",
             "if digest != FROZEN_PLAN_HASH:", "if False:",
             "tests/test_toy_benchmark.py::test_confirmatory_case_rejects_changed_plan_before_running"),
    Mutation("offline wheelhouse confinement", "scripts/case_wheels.py",
             " or path.parent != wheelhouse", "",
             "tests/test_case_wheels.py::test_resolver_report_must_reference_intact_local_wheels[outside]"),
    Mutation("offline resolution wheel hash", "scripts/case_wheels.py",
             "if reported is not None and reported != digest:", "if False:",
             "tests/test_case_wheels.py::test_resolver_report_must_reference_intact_local_wheels[hash]"),
    Mutation("offline source archive hash", "scripts/case_wheels.py",
             "if digest != expected_sha256:", "if False:",
             "tests/test_case_wheels.py::test_source_archive_hash_is_checked_before_loading_build_tools"),
    Mutation("offline built wheel filename", "scripts/lock_case_dependencies.py",
             "if not isinstance(filename, str) or not _WHEEL.fullmatch(filename):", "if False:",
             "tests/test_case_wheels.py::test_source_build_rejects_inconsistent_output_receipt[../escaped.whl-True]"),
    Mutation("offline built wheel hash", "scripts/lock_case_dependencies.py",
             'if _file_sha256(exported) != receipt.get("wheel_sha256"):', "if False:",
             "tests/test_case_wheels.py::test_source_build_rejects_inconsistent_output_receipt"
             "[fixture-1.0-py3-none-any.whl-False]"),
    Mutation("native toolchain manifest pin", "scripts/case_wheels.py",
             "if hashlib.sha256(contents).hexdigest() != expected_sha256:", "if False:",
             "tests/test_case_wheels.py::test_native_toolchain_pin_covers_all_compiler_files[manifest]"),
    Mutation("native toolchain pinned files", "scripts/case_wheels.py",
             'if files != pin.get("files"):', "if False:",
             "tests/test_case_wheels.py::test_native_toolchain_pin_covers_all_compiler_files[bytes]"),
    Mutation("offline OCI blob digest", "scripts/assemble_case_image.py",
             "if blob and _file_sha256(target) != blob[1]:", "if False:",
             "tests/test_case_image.py::test_local_oci_layout_is_bound_to_the_image_id[blob]"),
    Mutation("runtime verification receipt binding", "scripts/assemble_case_image.py",
             "if json.loads(replay_bytes) != expected:", "if False:",
             "tests/test_case_image.py::test_runtime_stage_uses_the_exact_verified_closure[replay]"),
    Mutation("runtime wheel hash", "scripts/assemble_case_image.py",
             'if _file_sha256(staged) != artifact["sha256"]:', "if False:",
             "tests/test_case_image.py::test_runtime_stage_uses_the_exact_verified_closure[wheel]"),
    Mutation("case report ranking identity", "mergelens/report/case.py",
             "row.run_id != run.run_id or row.case_id != case.case_id for row in rankings",
             "row.case_id != case.case_id for row in rankings",
             "tests/test_toy_benchmark.py::test_staged_report_rejects_inconsistent_archives[identity]"),
    Mutation("case report fixed test history binding", "mergelens/report/case.py",
             'or binding["test_history_sha256"] != sha256(history).hexdigest()', "",
             "tests/test_toy_benchmark.py::test_staged_report_rejects_inconsistent_archives[history]"),
    Mutation("case report random sample count", "mergelens/report/case.py",
             "or len(orders) != RANDOM_SHUFFLES", "",
             "tests/test_toy_benchmark.py::test_staged_report_rejects_inconsistent_archives[random]"),
    Mutation("staged pilot output disjointness", "mergelens/bench/pilot.py",
             "if output.is_relative_to(source) or source.is_relative_to(output):",
             "if False:",
             "tests/test_toy_benchmark.py::test_staged_pilot_refuses_invalid_environment_or_output_before_running"
             "[output-disjoint]"),
    Mutation("APFD formula", "mergelens/evalkit/__init__.py",
             "return 1 - Fraction(first, n) + Fraction(1, 2 * n)", "return 1 - Fraction(first, n)",
             "tests/test_evalkit.py::test_apfd_uses_first_positive_position_and_half_test_correction"),
    Mutation("bootstrap interval", "mergelens/evalkit/__init__.py",
             "_percentile(means, 0.975)", "max(case_values)",
             "tests/test_evalkit.py::test_bootstrap_interval_uses_percentiles_of_resampled_means"),
    Mutation("tie-break rule", "mergelens/rankers/__init__.py",
             "(-entry[1], times[entry[0]], entry[0])", "(-entry[1], times[entry[0]])",
             "tests/test_rankers.py::test_coverage_ties_break_by_duration_then_identifier"),
    Mutation("coverage duration tie-break", "mergelens/rankers/__init__.py",
             "(-entry[1], times[entry[0]], entry[0])", "(-entry[1], entry[0])",
             "tests/test_rankers.py::test_coverage_ties_break_by_duration_then_identifier"),
    Mutation("rank coverage provenance", "mergelens/features/stored.py",
             'if provenance["base_commit"] != base_commit:', "if False:",
             "tests/test_rank_command.py::test_rank_uses_collection_revision_when_saved_head_moves"),
    Mutation("rank input content hash", "mergelens/features/stored.py",
             "if sha256(contents).hexdigest() != expected_sha256:", "if False:",
             "tests/test_stored_rank_inputs.py::test_detects_changed_input_bytes"),
    Mutation("publish rank input provenance", CASE,
             "save_benchmark_inputs(directory, case.identity.fixed_commit, records, coverage_scope=scope)", "pass",
             "tests/test_toy_benchmark.py::test_pipeline_seals_fixed_only_features_before_reading_real_outcome_paths"),
    Mutation("rank permutation", "mergelens/rank.py",
             "if len(ranked) != len(tests) or {entry[0] for entry in ranked} != expected:", "if False:",
             "tests/test_rank_command.py::test_rank_rejects_non_permutation"),
    Mutation("rank deterministic tie-break", "mergelens/rank.py",
             "(-entry[1], entry[0])", "(-entry[1],)",
             "tests/test_rank_command.py::test_toy_rank_matches_snapshot_and_is_byte_deterministic"),
    Mutation("rank explanations", "mergelens/rank.py",
             "if any(not reasons or any(not reason.strip() for reason in reasons) for _, _, reasons in ranked):",
             "if False:", "tests/test_rank_command.py::test_rank_rejects_missing_reasons[reasons0]"),
    Mutation("toy report label", "mergelens/report/toy.py",
             '_TOY_DATA = "TOY DATA"', '_TOY_DATA = ""',
             "tests/test_report_command.py::test_toy_report_markdown_matches_snapshot"),
    Mutation("toy report exact commits", "mergelens/report/toy.py",
             "case['base']", "case['case_id']",
             "tests/test_report_command.py::test_toy_report_markdown_matches_snapshot"),
    Mutation("changed-file tie-break", "mergelens/rankers/__init__.py",
             "(-entry[1], entry[0])", "(-entry[1],)",
             "tests/test_rankers.py::test_changed_file_ties_break_by_identifier"),
    Mutation("random average", CASE,
             "receipt.random_orders[setting] if", "receipt.random_orders[setting][:1] if",
             "tests/test_toy_benchmark.py::test_toy_pipeline_persists_rankings_before_changed_run_and_reports"),
    Mutation("Recall@0 cutoff", "mergelens/evalkit/__init__.py",
             "sum(ordered[:k]) / positives", "sum(ordered[:max(k, 1)]) / positives",
             "tests/test_evalkit.py::test_recall_at_zero_counts_no_tests"),
    Mutation("bootstrap lower endpoint", "mergelens/evalkit/__init__.py",
             "_percentile(means, 0.025)", "min(case_values)",
             "tests/test_evalkit.py::test_bootstrap_lower_endpoint_uses_resampled_means"),
    Mutation("large-sample Wilcoxon", "mergelens/evalkit/__init__.py",
             "p_value = math.erfc(deviation / (sd * math.sqrt(2)))", "p_value = 1.0",
             "tests/test_evalkit.py::test_paired_wilcoxon_uses_corrected_normal_approximation_above_fifty_pairs"),
    Mutation("preflight TCP timeout", "scripts/preflight.py",
             "connection.settimeout(3)", "pass",
             "tests/test_preflight.py::test_preflight_sets_three_second_timeout_before_connect"),
    Mutation("pytest skip check", "scripts/verify_all.py",
             "\n    if skipped:\n", "\n    if False:\n",
             "tests/test_verifier.py::test_verifier_rejects_pytest_skips[sandbox]"),
    Mutation("unreadable JUnit report", "scripts/verify_all.py",
             '\n        return False, f"{detail}, could not read JUnit report: {error}"\n',
             "\n        return True, detail\n",
             "tests/test_verifier.py::test_verifier_rejects_missing_or_invalid_junit[missing-default]"),
    Mutation("invalid JUnit report structure", "scripts/verify_all.py",
             '\n        return False, f"{detail}, invalid JUnit report"\n', "\n        return True, detail\n",
             "tests/test_verifier.py::test_verifier_rejects_missing_or_invalid_junit[wrong-root-sandbox]"),
    Mutation("nonzero pytest suite exit", "scripts/verify_all.py",
             "\n    if suite.returncode:\n", "\n    if False:\n",
             "tests/test_verifier.py::test_verifier_rejects_nonzero_suite_exit[sandbox]"),
    Mutation("leftover container verdict", "scripts/verify_all.py",
             '\n        check("no leftover MergeLens containers", not leftovers,',
             '\n        check("no leftover MergeLens containers", True,',
             "tests/test_verifier.py::test_verifier_rejects_leftover_containers"),
    Mutation("dirty Git verdict", "scripts/verify_all.py",
             '\n    check("git status clean", end.returncode == 0 and not end.stdout,',
             '\n    check("git status clean", end.returncode == 0,',
             "tests/test_verifier.py::test_verifier_rejects_dirty_git_status"),
    Mutation("temporary directory cleanup verdict", "scripts/verify_all.py",
             '\n        check("temporary copy cleanup", False,',
             '\n        check("temporary copy cleanup", True,',
             "tests/test_verifier.py::test_verifier_rejects_temporary_directory_cleanup_error"),
    Mutation("initial Git status failure verdict", "scripts/verify_all.py",
             "\n    if start.returncode:\n", "\n    if False:\n",
             "tests/test_verifier.py::test_verifier_rejects_failed_git_status[initial]"),
    Mutation("final Git status failure verdict", "scripts/verify_all.py",
             '\n    check("git status clean", end.returncode == 0 and not end.stdout,',
             '\n    check("git status clean", not end.stdout,',
             "tests/test_verifier.py::test_verifier_rejects_failed_git_status[final]"),
    Mutation("clean snapshot archive filter", "scripts/verify_all.py",
             '\n            snapshot.extractall(destination, filter="data")\n',
             '\n            snapshot.extractall(destination, filter="fully_trusted")\n',
             "tests/test_verifier.py::test_clean_snapshot_uses_data_filter"),
    Mutation("snapshot nested link rejection", "scripts/verify_all.py",
             "\n        if path.is_symlink():\n", "\n        if False:\n",
             "tests/test_verifier.py::test_dirty_snapshot_refuses_nested_links"),
    Mutation("mutation site count", "scripts/verify_all.py",
             "\n    if original.count(before) != 1:\n", "\n    if False:\n",
             "tests/test_verifier.py::test_mutation_requires_single_site[ambiguous]"),
    Mutation("mutation file restoration", "scripts/verify_all.py",
             "\n        path.write_bytes(original)\n", "\n        pass\n",
             "tests/test_verifier.py::test_mutation_restores_file_when_pytest_raises"),
    Mutation("mutation target failure identity", "scripts/verify_all.py",
             '\n        or line.startswith(f"{expected} - ")\n', "\n        or line.startswith(expected)\n",
             "tests/test_verifier.py::test_mutation_requires_intended_test_failure[prefix]"),
    Mutation("mutation pytest exit status", "scripts/verify_all.py",
             "\n    if result.returncode == 1 and any(\n", "\n    if any(\n",
             "tests/test_verifier.py::test_mutation_requires_intended_test_failure[unexpected-exit]"),
    Mutation("runner argument type", RUNNER, "not isinstance(arg, str)", "False",
             "tests/test_runner.py::test_rejects_invalid_runner_options_before_staging[non-string]"),
    Mutation("runner argument NUL rejection", RUNNER, r' or "\0" in arg', "",
             "tests/test_runner.py::test_rejects_invalid_runner_options_before_staging[nul]"),
    Mutation("runner Python invocation form", RUNNER,
             'or (command[0] == "python" and', 'or (False and',
             "tests/test_runner.py::test_rejects_invalid_runner_options_before_staging[python-form]"),
    Mutation("runner positive timeout", RUNNER, "0 < timeout_s <= CASE_TIMEOUT", "0 <= timeout_s <= CASE_TIMEOUT",
             "tests/test_runner.py::test_rejects_invalid_runner_options_before_staging[zero-timeout]"),
    Mutation("runner maximum timeout", RUNNER, "0 < timeout_s <= CASE_TIMEOUT", "0 < timeout_s",
             "tests/test_runner.py::test_rejects_invalid_runner_options_before_staging[excess-timeout]"),
    Mutation("runner image validation", RUNNER, 'if image != IMAGE and not re.fullmatch', "if False and not re.fullmatch",
             "tests/test_runner.py::test_rejects_invalid_runner_options_before_staging[image]"),
    Mutation("runner duplicate artifact names", RUNNER, "len(set(names)) != len(names) or any(", "any(",
             "tests/test_runner.py::test_rejects_invalid_runner_options_before_staging[input-artifact-collision]"),
    Mutation("scratch inode cap", RUNNER, "nr_inodes=4096", "nr_inodes=8192", RUNNER_TEST),
    Mutation("scratch execution restriction", RUNNER, "rw,noexec,nosuid,nodev", "rw,exec,nosuid,nodev", RUNNER_TEST),
    Mutation("Docker log file size", RUNNER, '"max-size=2m"', '"max-size=4m"', RUNNER_TEST),
    Mutation("Docker log rotation count", RUNNER, '"max-file=1"', '"max-file=2"', RUNNER_TEST),
    Mutation("explicit Docker environment", RUNNER, '"--env", "HOME=/scratch"', '"--env", "HOME"', RUNNER_TEST),
    Mutation("cleanup after create attempt", RUNNER, "            attempted_create = True",
             "            attempted_create = False",
             "tests/test_runner.py::test_timed_out_create_attempts_exact_cleanup[removed]"),
    Mutation("Docker volume cleanup", RUNNER, '"rm", "--force", "--volumes", name', '"rm", "--force", name',
             "tests/test_runner.py::test_timed_out_create_attempts_exact_cleanup[removed]"),
    Mutation("cleanup when container already absent", RUNNER,
             'cleanup.returncode and "No such container" not in cleanup.stderr', "cleanup.returncode",
             "tests/test_runner.py::test_timed_out_create_attempts_exact_cleanup[already-absent]"),
    Mutation("toy report dataset label validation", "mergelens/report/toy.py",
             ' or saved.get("data") != _TOY_DATA', "",
             "tests/test_report_command.py::test_report_rejects_mismatched_archive_metadata[dataset-label]"),
    Mutation("toy report source run identity", "mergelens/report/toy.py",
             ' or saved["run_id"] != run_id', "",
             "tests/test_report_command.py::test_report_rejects_mismatched_archive_metadata[run-id]"),
    Mutation("toy report source commit validation", "mergelens/report/toy.py",
             'or records[0].git_commit != saved["git_commit"]', "",
             "tests/test_report_command.py::test_report_rejects_mismatched_benchmark_commit"),
    Mutation("toy report Markdown head commit", "mergelens/report/toy.py",
             "case['head']", "case['case_id']",
             "tests/test_report_command.py::test_toy_report_markdown_matches_snapshot"),
    Mutation("toy report JSON label", "mergelens/report/toy.py",
             "json.dumps(report, allow_nan=False", 'json.dumps({**report, "data": ""}, allow_nan=False',
             "tests/test_report_command.py::test_toy_report_json_schema"),
    Mutation("toy report exclusive destination", "mergelens/report/toy.py",
             "\n        directory.mkdir()\n", "\n        directory.mkdir(exist_ok=True)\n",
             "tests/test_report_command.py::test_regenerating_a_report_uses_a_new_run_id"),
    Mutation("toy report strict UTF-8", "mergelens/report/toy.py",
             '_markdown(report).encode("utf-8")', '_markdown(report).encode("utf-8", errors="replace")',
             "tests/test_report_command.py::test_report_rejects_invalid_text_before_writing"),
    Mutation("toy report partial write rollback", "mergelens/report/toy.py",
             "\n            path.unlink()\n", "\n            pass\n",
             "tests/test_report_command.py::test_report_removes_partial_export_after_write_error"),
)


def _run(argv, *, cwd=ROOT, env=None) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(argv, cwd=cwd, env=env, capture_output=True, check=False)
    except OSError as error:
        return subprocess.CompletedProcess(argv, 127, b"", str(error).encode())


def _output(result: subprocess.CompletedProcess) -> str:
    return (result.stdout + result.stderr).decode("utf-8", errors="replace").replace("\r\n", "\n").strip()


def _pytest(worktree: Path, cache: Path, *options: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["HYPOTHESIS_STORAGE_DIRECTORY"] = str(cache.parent / "hypothesis")
    argv = [
        sys.executable, "-B", "-m", "pytest", "-q", "--color=no", "-p", "no:cacheprovider",
        "--basetemp", str(cache), *options,
    ]
    return _run(argv, cwd=worktree, env=env)


def _suite_result(suite: subprocess.CompletedProcess, report_path: Path) -> tuple[bool, str]:
    detail = f"pytest exit {suite.returncode}"
    if suite.returncode:
        return False, detail
    try:
        report = ElementTree.parse(report_path)
    except (OSError, ElementTree.ParseError) as error:
        return False, f"{detail}, could not read JUnit report: {error}"
    if report.getroot().tag != "testsuites" or report.find("testsuite") is None:
        return False, f"{detail}, invalid JUnit report"
    skipped = sum(
        item.get("type") != "pytest.xfail" for item in report.iterfind("testsuite/testcase/skipped")
    )
    if skipped:
        return False, f"{detail}, {skipped} skipped"
    return True, detail


def _snapshot(destination: Path, dirty: bool) -> None:
    if dirty:
        # Assess current edits without overwriting them. The clean-tree check still fails.
        directories = ("mergelens", "scripts", "tests")
        config_files = ("pyproject.toml", "pytest.ini")
        for name in (*directories, *config_files):
            if (ROOT / name).is_symlink():
                raise RuntimeError(f"symbolic link at snapshot source: {name}")

        destination.mkdir()
        for name in directories:
            shutil.copytree(
                ROOT / name, destination / name, symlinks=True,
                ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache", ".hypothesis"),
            )
        for name in config_files:
            shutil.copyfile(ROOT / name, destination / name, follow_symlinks=False)
    else:
        archive = _run([*GIT, "archive", "--format=tar", "HEAD"])
        if archive.returncode:
            raise RuntimeError(_output(archive))
        with tarfile.open(fileobj=io.BytesIO(archive.stdout)) as snapshot:
            snapshot.extractall(destination, filter="data")

    for path in destination.rglob("*"):
        if path.is_symlink():
            relative = path.relative_to(destination)
            raise RuntimeError(f"symbolic link in verification snapshot: {relative}")


def _mutate(worktree: Path, cache: Path, mutation: Mutation) -> tuple[bool, str]:
    path = worktree / mutation.file
    original = path.read_bytes()
    before, after = mutation.original.encode(), mutation.replacement.encode()
    if original.count(before) != 1:
        return False, "expected a single mutation site"
    try:
        path.write_bytes(original.replace(before, after, 1))
        result = _pytest(worktree, cache, "--tb=line", "-x", mutation.test)
    finally:
        path.write_bytes(original)
    output = _output(result)
    expected = f"FAILED {mutation.test}"
    if result.returncode == 1 and any(
        line == expected
        or line.startswith(f"{expected} - ")
        or ("[" not in mutation.test and line.startswith(f"{expected}["))
        for line in output.splitlines()
    ):
        return True, "target test failed"
    excerpt = next(
        (line for line in output.splitlines() if "Error:" in line or line.startswith("ERROR:")),
        output.splitlines()[-1] if output else "no test output",
    )
    return False, f"target did not detect mutation (pytest exit {result.returncode}, {excerpt})"


def main() -> int:
    failures = []

    def check(label: str, passed: bool, detail: str = "") -> None:
        print(f"{'PASS' if passed else 'FAIL'} {label}" + (f" — {detail}" if detail else ""), flush=True)
        if not passed:
            failures.append(label)

    start = _run([*GIT, "status", "--porcelain"])
    if start.returncode:
        check("initial git status", False, _output(start))
    dirty = bool(start.returncode or start.stdout)
    if dirty:
        print("Mutation checks use a temporary copy because Git status did not confirm a clean workspace.", flush=True)
    cache = ROOT / ".pytest_cache"
    cache.mkdir(exist_ok=True)
    try:
        with TemporaryDirectory(dir=cache, prefix="verification-") as directory:
            scratch = Path(directory)
            for name, options in (("default test suite", ()), ("sandbox test suite", ("-m", "sandbox"))):
                suite_cache = scratch / name.replace(" ", "-")
                report_path = suite_cache.with_suffix(".xml")
                suite = _pytest(
                    ROOT, suite_cache, "--tb=short", "--continue-on-collection-errors",
                    f"--junitxml={report_path}", *options,
                )
                output = _output(suite)
                if output:
                    print(output, flush=True)
                passed, detail = _suite_result(suite, report_path)
                check(name, passed, detail)

            tree = scratch / "snapshot"
            try:
                _snapshot(tree, dirty)
            except (OSError, RuntimeError, tarfile.TarError) as error:
                for mutation in MUTATIONS:
                    check(mutation.name, False, f"temporary snapshot unavailable: {error}")
            else:
                for index, mutation in enumerate(MUTATIONS):
                    try:
                        passed, detail = _mutate(tree, scratch / f"m{index}", mutation)
                    except OSError as error:
                        passed, detail = False, str(error)
                    check(mutation.name, passed, detail)
    except OSError as error:
        check("temporary copy cleanup", False, str(error))

    try:
        leftovers = SandboxRunner().list_containers()
    except (SandboxError, subprocess.TimeoutExpired) as error:
        check("no leftover MergeLens containers", False, str(error))
    else:
        check("no leftover MergeLens containers", not leftovers, ", ".join(leftovers))
    end = _run([*GIT, "status", "--porcelain"])
    check("git status clean", end.returncode == 0 and not end.stdout,
          _output(end) if end.returncode else "workspace has changes" if end.stdout else "")
    if failures:
        print("NOT VERIFIED — " + ", ".join(failures), flush=True)
        return 1
    print("VERIFIED", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
