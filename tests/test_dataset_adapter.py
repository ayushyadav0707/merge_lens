import subprocess
from types import SimpleNamespace

from mergelens.bench.reproduce import git_environment, reproduce
from mergelens.bench.toy import CaseOutcome, create_case, toy_cases

REVISION = "a" * 40
IMAGE = "sha256:" + "b" * 64
LOCK_HASH = "c" * 64


def test_toy_adapter_emits_observed_case_record_and_reverse_patch(tmp_path):
    from mergelens.bench.adapters import ToyAdapter
    from mergelens.bench.manifest import CaseRecord

    spec = next(spec for spec in toy_cases() if spec.add_probe)
    case = create_case(spec, tmp_path / "case", REVISION, IMAGE, LOCK_HASH)
    baseline = SimpleNamespace(stable=("a", "b"), flaky=("c",), baseline_failing=("d",))
    tests = tuple(SimpleNamespace(preexisting=value) for value in (True, False, True))
    outcome = CaseOutcome(case, True, baseline, tests, {}, {}, None, "")

    record, patch = ToyAdapter().adapt(outcome)

    assert record == CaseRecord(
        spec.case_id, "toy", REVISION, "toy", case.identity.fixed_commit, case.identity.buggy_commit,
        "3.11", LOCK_HASH, IMAGE, True, 2, 1, 1, 2, "accepted", None,
    )
    changed = tmp_path / "reversed"
    assert reproduce(case.fixed, patch, changed).applied
    module = f"{spec.module}.py"
    buggy = subprocess.check_output(
        ["git", f"--git-dir={case.directory / 'git'}", "show", f"{record.buggy_commit}:{module}"],
        cwd=case.directory, env=git_environment(),
    )
    assert (changed / module).read_bytes() == buggy
    assert not (changed / "test_new_probe.py").exists()


def test_toy_adapter_preserves_exclusion_without_inventing_counts(tmp_path):
    from mergelens.bench.adapters import ToyAdapter

    case = create_case(toy_cases()[0], tmp_path / "case", REVISION, None, LOCK_HASH)
    outcome = CaseOutcome(case, False, None, (), {}, {}, "patch did not apply", "git apply failed")

    record, patch = ToyAdapter().adapt(outcome)

    assert patch == case.patch
    assert record.status == "excluded"
    assert record.exclusion_reason == "patch did not apply"
    assert record.reverse_patch_applies is False
    assert record.image_digest is None
    assert (record.stable_count, record.flaky_count, record.baseline_failing_count, record.preexisting_count) == (
        None, None, None, None,
    )
