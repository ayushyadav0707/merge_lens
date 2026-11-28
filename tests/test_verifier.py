import io
import shutil
import tarfile
from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired

import pytest

from scripts import verify_all


@pytest.fixture
def snapshot_source(tmp_path, monkeypatch):
    root = tmp_path / "workspace"
    for name in ("mergelens", "tests", "scripts"):
        (root / name).mkdir(parents=True)
    (root / "pytest.ini").write_text("[pytest]\n", encoding="utf-8")
    (root / "pyproject.toml").write_text("[project]\n", encoding="utf-8")
    (root / "scripts" / "example.py").write_text("example = True\n", encoding="utf-8")
    monkeypatch.setattr(verify_all, "ROOT", root)
    return root


def test_dirty_snapshot_copies_without_following_links(snapshot_source, tmp_path, monkeypatch):
    original = shutil.copytree
    sources = set()

    def copytree(source, destination, *, symlinks=False, ignore=None):
        assert symlinks, "snapshot would follow symbolic links"
        sources.add(source.name)
        return original(source, destination, symlinks=symlinks, ignore=ignore)

    monkeypatch.setattr(verify_all.shutil, "copytree", copytree)
    output = tmp_path / "snapshot"
    verify_all._snapshot(output, dirty=True)
    assert sources == {"mergelens", "tests", "scripts"}
    assert (output / "scripts" / "example.py").read_text() == "example = True\n"


def test_dirty_snapshot_refuses_linked_source_root(snapshot_source, tmp_path, monkeypatch):
    original = Path.is_symlink

    def is_symlink(path):
        return path == snapshot_source / "tests" or original(path)

    monkeypatch.setattr(Path, "is_symlink", is_symlink)
    output = tmp_path / "snapshot"
    with pytest.raises(RuntimeError, match="symbolic link"):
        verify_all._snapshot(output, dirty=True)
    assert not output.exists()


def test_dirty_snapshot_refuses_nested_links(snapshot_source, tmp_path):
    target = tmp_path / "outside-snapshot.txt"
    target.write_text("test fixture", encoding="utf-8")
    linked = snapshot_source / "tests" / "linked.txt"
    try:
        linked.symlink_to(target)
    except (NotImplementedError, PermissionError):
        pytest.skip("symbolic links unavailable")

    with pytest.raises(RuntimeError, match="symbolic link"):
        verify_all._snapshot(tmp_path / "snapshot", dirty=True)


def test_clean_snapshot_uses_data_filter(tmp_path, monkeypatch):
    archive = io.BytesIO()
    contents = b"example = True\n"
    with tarfile.open(fileobj=archive, mode="w") as bundle:
        member = tarfile.TarInfo("scripts/example.py")
        member.size = len(contents)
        bundle.addfile(member, io.BytesIO(contents))

    def git_archive(argv):
        assert argv == [*verify_all.GIT, "archive", "--format=tar", "HEAD"]
        return CompletedProcess(argv, 0, archive.getvalue(), b"")

    extract = tarfile.TarFile.extractall

    def extract_with_data_filter(bundle, destination, *, filter):
        assert filter == "data"
        extract(bundle, destination, filter=filter)

    monkeypatch.setattr(verify_all, "_run", git_archive)
    monkeypatch.setattr(tarfile.TarFile, "extractall", extract_with_data_filter)
    destination = tmp_path / "snapshot"
    verify_all._snapshot(destination, dirty=False)
    assert (destination / "scripts" / "example.py").read_bytes() == contents


@pytest.fixture
def mutation_target(tmp_path):
    path = tmp_path / "example.py"
    path.write_bytes(b"# \xc3\xa9\r\nbefore\r\n")
    mutation = verify_all.Mutation("example", path.name, "before", "after", "test_example.py::test_target")
    return path, mutation


@pytest.mark.parametrize("contents", [b"missing\n", b"before\nbefore\n"], ids=["missing", "ambiguous"])
def test_mutation_requires_single_site(tmp_path, monkeypatch, mutation_target, contents):
    path, mutation = mutation_target
    path.write_bytes(contents)
    monkeypatch.setattr(verify_all, "_pytest", lambda *_: pytest.fail("pytest ran without a single mutation site"))

    assert verify_all._mutate(tmp_path, tmp_path / "cache", mutation) == (False, "expected a single mutation site")
    assert path.read_bytes() == contents


def test_mutation_restores_file_when_pytest_raises(tmp_path, monkeypatch, mutation_target):
    path, mutation = mutation_target
    original = path.read_bytes()

    def fail_to_run(*args):
        assert path.read_bytes() == b"# \xc3\xa9\r\nafter\r\n"
        raise OSError("simulated pytest launch failure")

    monkeypatch.setattr(verify_all, "_pytest", fail_to_run)
    with pytest.raises(OSError, match="simulated pytest launch failure"):
        verify_all._mutate(tmp_path, tmp_path / "cache", mutation)
    assert path.read_bytes() == original


@pytest.mark.parametrize(
    ("exit_code", "summary", "caught"),
    [
        pytest.param(1, "FAILED test_example.py::test_target - assert False", True, id="target"),
        pytest.param(1, "FAILED test_example.py::test_target[one] - assert False", True, id="parameter"),
        pytest.param(1, "FAILED test_example.py::test_target_extra - assert False", False, id="prefix"),
        pytest.param(1, "ERROR test_example.py::test_target - RuntimeError", False, id="setup-error"),
        pytest.param(2, "FAILED test_example.py::test_target - assert False", False, id="unexpected-exit"),
    ],
)
def test_mutation_requires_intended_test_failure(tmp_path, monkeypatch, mutation_target, exit_code, summary, caught):
    path, mutation = mutation_target
    original = path.read_bytes()
    cache = tmp_path / "cache"

    def run_target(worktree, cache_path, *options):
        assert worktree == tmp_path and cache_path == cache
        assert options == ("--tb=line", "-x", mutation.test)
        assert path.read_bytes() == b"# \xc3\xa9\r\nafter\r\n"
        return CompletedProcess([], exit_code, summary.encode(), b"")

    monkeypatch.setattr(verify_all, "_pytest", run_target)
    passed, _ = verify_all._mutate(tmp_path, cache, mutation)
    assert passed is caught
    assert path.read_bytes() == original


def test_docker_listing_timeout_still_prints_final_verdict(tmp_path, monkeypatch, capsys):
    def successful(*args, **kwargs):
        return CompletedProcess(args, 0, b"", b"")

    def successful_suite(worktree, cache, *options):
        cache.with_suffix(".xml").write_text("<testsuites><testsuite /></testsuites>", encoding="utf-8")
        return successful()

    def time_out(*args, **kwargs):
        raise TimeoutExpired(["docker", "ps"], 1)

    monkeypatch.setattr(verify_all, "ROOT", tmp_path)
    monkeypatch.setattr(verify_all, "MUTATIONS", ())
    monkeypatch.setattr(verify_all, "_run", successful)
    monkeypatch.setattr(verify_all, "_pytest", successful_suite)
    monkeypatch.setattr(verify_all, "_snapshot", lambda path, dirty: path.mkdir())
    monkeypatch.setattr(verify_all.SandboxRunner, "list_containers", time_out)

    assert verify_all.main() == 1
    lines = capsys.readouterr().out.splitlines()
    assert "PASS git status clean" in lines
    assert lines[-1] == "NOT VERIFIED — no leftover MergeLens containers"
    assert sum(line.startswith(("VERIFIED", "NOT VERIFIED")) for line in lines) == 1


@pytest.mark.parametrize("skip_in", ["none", "default", "sandbox", "collection"])
def test_verifier_rejects_pytest_skips(snapshot_source, monkeypatch, capsys, skip_in):
    (snapshot_source / "pytest.ini").write_text(
        '[pytest]\naddopts = -m "not sandbox"\nmarkers = sandbox: fixture suite\n',
        encoding="utf-8",
    )
    (snapshot_source / "tests" / "test_example.py").write_text(
        f"""import pytest

@pytest.mark.skipif({skip_in == 'default'}, reason="default test skipped")
def test_default():
    assert True

@pytest.mark.sandbox
@pytest.mark.skipif({skip_in == 'sandbox'}, reason="sandbox test skipped")
def test_sandbox():
    assert True

@pytest.mark.xfail(reason="expected failure", strict=True)
def test_expected_failure():
    assert False
""",
        encoding="utf-8",
    )
    if skip_in == "collection":
        (snapshot_source / "tests" / "test_unavailable.py").write_text(
            'import pytest\npytest.skip("fixture unavailable", allow_module_level=True)\n',
            encoding="utf-8",
        )

    # Keep real pytest subprocesses but isolate this test from Git and Docker.
    monkeypatch.setattr(verify_all, "GIT", ["fixture-git"])
    run = verify_all._run

    def run_without_git(argv, **kwargs):
        if argv[0] == "fixture-git":
            return CompletedProcess(argv, 0, b"", b"")
        return run(argv, **kwargs)

    monkeypatch.setattr(verify_all, "_run", run_without_git)
    monkeypatch.setattr(verify_all, "MUTATIONS", ())
    monkeypatch.setattr(verify_all, "_snapshot", lambda path, dirty: path.mkdir())
    monkeypatch.setattr(verify_all.SandboxRunner, "list_containers", lambda self: [])

    result = verify_all.main()
    lines = capsys.readouterr().out.splitlines()
    expected_failures = [
        f"{name} test suite" for name in ("default", "sandbox")
        if skip_in in (name, "collection")
    ]
    for name in expected_failures:
        assert f"FAIL {name} — pytest exit 0, 1 skipped" in lines

    if expected_failures:
        assert result == 1
        assert lines[-1] == "NOT VERIFIED — " + ", ".join(expected_failures)
    else:
        assert result == 0
        assert lines[-1] == "VERIFIED"


@pytest.fixture
def run_verifier_verdict(tmp_path, monkeypatch, capsys):
    valid_report = "<testsuites><testsuite /></testsuites>"

    def run(
        *,
        suite="sandbox",
        report=valid_report,
        suite_exit=0,
        containers=(),
        git_status=b"",
        git_error_at=None,
    ):
        git_checks = iter(("initial", "final"))

        def run_git(argv):
            assert argv == [*verify_all.GIT, "status", "--porcelain"]
            stage = next(git_checks)
            if stage == git_error_at:
                return CompletedProcess(argv, 128, b"", b"fatal: unable to read Git index\n")
            return CompletedProcess(argv, 0, git_status if stage == "final" else b"", b"")

        def run_suite(worktree, cache, *options):
            suite_name = "sandbox" if options[-2:] == ("-m", "sandbox") else "default"
            xml, exit_code = (report, suite_exit) if suite_name == suite else (valid_report, 0)
            if xml is not None:
                report_option = next(option for option in options if option.startswith("--junitxml="))
                report_path = Path(report_option.removeprefix("--junitxml="))
                report_path.write_text(xml, encoding="utf-8")
            return CompletedProcess(options, exit_code, b"", b"")

        monkeypatch.setattr(verify_all, "ROOT", tmp_path)
        monkeypatch.setattr(verify_all, "MUTATIONS", ())
        monkeypatch.setattr(verify_all, "_run", run_git)
        monkeypatch.setattr(verify_all, "_pytest", run_suite)
        monkeypatch.setattr(verify_all, "_snapshot", lambda path, dirty: path.mkdir())
        monkeypatch.setattr(verify_all.SandboxRunner, "list_containers", lambda self: containers)

        result = verify_all.main()
        return result, capsys.readouterr().out.splitlines()

    return run


@pytest.mark.parametrize("suite", ["default", "sandbox"])
@pytest.mark.parametrize(
    ("report", "diagnostic"),
    [
        pytest.param(None, "could not read JUnit report:", id="missing"),
        pytest.param("<testsuites>", "could not read JUnit report:", id="malformed"),
        pytest.param("<other><testsuite /></other>", "invalid JUnit report", id="wrong-root"),
        pytest.param("<testsuites />", "invalid JUnit report", id="missing-suite"),
    ],
)
def test_verifier_rejects_missing_or_invalid_junit(run_verifier_verdict, suite, report, diagnostic):
    result, lines = run_verifier_verdict(suite=suite, report=report)

    assert result == 1
    assert any(line.startswith(f"FAIL {suite} test suite — pytest exit 0, {diagnostic}") for line in lines)
    assert lines[-1] == f"NOT VERIFIED — {suite} test suite"


@pytest.mark.parametrize("suite", ["default", "sandbox"])
def test_verifier_rejects_nonzero_suite_exit(run_verifier_verdict, suite):
    result, lines = run_verifier_verdict(suite=suite, suite_exit=2)

    assert result == 1
    assert f"FAIL {suite} test suite — pytest exit 2" in lines
    assert lines[-1] == f"NOT VERIFIED — {suite} test suite"


def test_verifier_rejects_leftover_containers(run_verifier_verdict):
    result, lines = run_verifier_verdict(containers=("mergelens-toy-container",))

    assert result == 1
    assert "FAIL no leftover MergeLens containers — mergelens-toy-container" in lines
    assert "PASS git status clean" in lines
    assert lines[-1] == "NOT VERIFIED — no leftover MergeLens containers"


def test_verifier_rejects_dirty_git_status(run_verifier_verdict):
    result, lines = run_verifier_verdict(git_status=b" M docs/STATUS.md\n")

    assert result == 1
    assert "FAIL git status clean — workspace has changes" in lines
    assert "PASS no leftover MergeLens containers" in lines
    assert lines[-1] == "NOT VERIFIED — git status clean"


def test_verifier_rejects_temporary_directory_cleanup_error(run_verifier_verdict, monkeypatch):
    class TemporaryDirectoryWithCleanupError(verify_all.TemporaryDirectory):
        def cleanup(self):
            super().cleanup()
            raise OSError("simulated cleanup failure")

    monkeypatch.setattr(verify_all, "TemporaryDirectory", TemporaryDirectoryWithCleanupError)
    result, lines = run_verifier_verdict()

    assert result == 1
    assert "PASS default test suite — pytest exit 0" in lines
    assert "PASS sandbox test suite — pytest exit 0" in lines
    assert "FAIL temporary copy cleanup — simulated cleanup failure" in lines
    assert "PASS no leftover MergeLens containers" in lines
    assert "PASS git status clean" in lines
    assert lines[-1] == "NOT VERIFIED — temporary copy cleanup"


@pytest.mark.parametrize(
    ("stage", "label"),
    [
        pytest.param("initial", "initial git status", id="initial"),
        pytest.param("final", "git status clean", id="final"),
    ],
)
def test_verifier_rejects_failed_git_status(run_verifier_verdict, stage, label):
    result, lines = run_verifier_verdict(git_error_at=stage)

    assert result == 1
    assert f"FAIL {label} — fatal: unable to read Git index" in lines
    assert "PASS no leftover MergeLens containers" in lines
    assert lines[-1] == f"NOT VERIFIED — {label}"
