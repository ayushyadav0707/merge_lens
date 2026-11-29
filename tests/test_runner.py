import base64
import json
import os
import stat
import sys
from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired

import pytest

from mergelens.runner import CASE_TIMEOUT, IMAGE, SandboxError, SandboxRunner, SandboxStatus, _execute


@pytest.mark.parametrize("command", [
    [], ["bash", "-c", "pytest"], ["python", "-c", "print(1)"],
    ["python", "-m"], ["python", "-m", "-x"], ["/usr/local/bin/pytest"],
])
def test_refuses_disallowed_command_before_docker(command, tmp_path):
    def unreachable(*args, **kwargs):
        pytest.fail("Docker was invoked before validating the command")

    repo = tmp_path / "repo"
    repo.mkdir()
    with pytest.raises(ValueError, match="allowlist"):
        SandboxRunner(execute=unreachable).run(command, repo, tmp_path / "artifacts")


@pytest.mark.parametrize(
    ("command", "options", "error"),
    [
        pytest.param(["pytest", 3], {}, "allowlist", id="non-string"),
        pytest.param(["pytest", "name\0suffix"], {}, "allowlist", id="nul"),
        pytest.param(["python", "-c", "pass"], {}, "allowlist", id="python-form"),
        pytest.param(["pytest"], {"timeout_s": 0}, "timeout", id="zero-timeout"),
        pytest.param(["pytest"], {"timeout_s": CASE_TIMEOUT + 1}, "timeout", id="excess-timeout"),
        pytest.param(["pytest"], {"image": "unapproved:local"}, "image", id="image"),
        pytest.param(["pytest"], {"artifacts": ["out", "out"]}, "duplicate", id="duplicate-artifact"),
        pytest.param(
            ["pytest"], {"artifacts": ["out"], "inputs": {"out": Path("unused")}},
            "duplicate", id="input-artifact-collision",
        ),
    ],
)
def test_rejects_invalid_runner_options_before_staging(tmp_path, monkeypatch, command, options, error):
    def unreachable(*args, **kwargs):
        pytest.fail("the runner performed work before validating its options")

    repo = tmp_path / "repo"
    repo.mkdir()
    output = tmp_path / "output"
    monkeypatch.setattr("mergelens.runner._stage_repository", unreachable)
    with pytest.raises(ValueError, match=error):
        SandboxRunner(execute=unreachable).run(command, repo, output, **options)
    assert not output.exists()


@pytest.fixture
def docker(tmp_path):
    if os.name != "posix":
        pytest.skip("sandbox staging uses POSIX directory descriptors")
    repo = tmp_path / "repository"
    repo.mkdir()
    calls = []

    def execute(argv, *, timeout):
        calls.append((argv, timeout))
        output = ""
        if argv[1] == "inspect":
            output = json.dumps(docker_state())
        if argv[1:3] == ["exec", "--workdir"] and argv[3] == "/scratch":
            output = base64.b64encode(b"result").decode() + "\n"
        return CompletedProcess(argv, 0, output, "")

    return repo, calls, execute


def docker_state(*, status="running", exit_code=0, oom=False, error=""):
    return {"Status": status, "ExitCode": exit_code, "OOMKilled": oom, "Error": error,
            "StartedAt": "0001-01-01T00:00:00Z" if status == "created" else "2026-11-27T00:00:00Z"}


def test_docker_create_limits_and_copies_outputs(docker, tmp_path, monkeypatch):
    repo, calls, execute = docker
    monkeypatch.setenv("MERGELENS_PRIVATE_TEST", "secret-value")
    outputs = tmp_path / "artifacts"
    (repo / "fixture.py").write_text("answer = 42\n")
    mounted = []

    def check_snapshot(argv, *, timeout):
        if argv[1] == "create":
            bind = next(arg for arg in argv if "dst=/repo" in arg)
            source = Path(bind.split("src=", 1)[1].split(",dst=", 1)[0])
            assert source != repo.resolve()
            assert (source / "fixture.py").read_text() == "answer = 42\n"
            (repo / "fixture.py").write_text("answer = 0\n")
            assert (source / "fixture.py").read_text() == "answer = 42\n"
            mounted.append(source)
        return execute(argv, timeout=timeout)

    result = SandboxRunner(execute=check_snapshot).run(["pytest", "-q"], repo, outputs, artifacts=["test.xml"])
    assert result.status is SandboxStatus.COMPLETED
    argv = calls[0][0]
    assert argv[1] == "create"
    for option, value in {"--network": "none", "--memory": "4g", "--memory-swap": "4g",
                          "--cpus": "2", "--user": "10001:10001", "--pull": "never"}.items():
        assert argv[argv.index(option) + 1] == value
    options = argv[2:argv.index(IMAGE)]
    mounts = [
        options[index + 1] if arg == "--mount" else arg.partition("=")[2]
        for index, arg in enumerate(options) if arg == "--mount" or arg.startswith("--mount=")
    ]
    assert mounts == [f"type=bind,src={mounted[0]},dst=/repo,readonly,bind-recursive=disabled"]
    assert not mounted[0].exists()
    assert options.count("--tmpfs") == 1
    assert options[options.index("--tmpfs") + 1] == (
        "/scratch:rw,noexec,nosuid,nodev,size=67108864,nr_inodes=4096,mode=1777"
    )
    assert not any(arg.startswith(("-v", "--volume", "--device", "--tmpfs=")) for arg in options)
    assert argv[argv.index("--log-driver") + 1] == "local"
    assert [options[i + 1] for i, item in enumerate(options) if item == "--log-opt"] == [
        "max-size=2m", "max-file=1", "compress=false",
    ]
    assert "--read-only" in argv
    assert argv[argv.index("--cap-drop") + 1] == "ALL"
    assert argv[argv.index("--security-opt") + 1] == "no-new-privileges"
    assert argv[argv.index("--pids-limit") + 1] == "256"
    assert all("secret-value" not in item and "MERGELENS_PRIVATE_TEST" not in item for item in argv)
    assert [options[i + 1] for i, item in enumerate(options) if item == "--env"] == [
        "HOME=/scratch", "TMPDIR=/scratch", "PYTHONDONTWRITEBYTECODE=1", "COVERAGE_FILE=/scratch/.coverage",
    ]
    assert calls[-1][0][1:3] == ["rm", "--force"]
    assert (outputs / "test.xml").read_text() == "result"


@pytest.mark.parametrize("already_absent", [False, True], ids=["removed", "already-absent"])
def test_timed_out_create_attempts_exact_cleanup(docker, tmp_path, already_absent):
    repo, _, _ = docker
    commands = []

    def execute(argv, *, timeout):
        commands.append(argv)
        if argv[1] == "create":
            raise TimeoutExpired(argv, timeout)
        assert argv[1] == "rm"
        return CompletedProcess(argv, int(already_absent), "",
                                "No such container" if already_absent else "")

    output = tmp_path / "artifacts"
    result = SandboxRunner(execute=execute).run(["pytest"], repo, output, artifacts=["test.xml"])
    assert result.status is SandboxStatus.TIMEOUT
    create, remove = commands
    name = create[create.index("--name") + 1]
    assert remove == ["docker", "rm", "--force", "--volumes", name]
    assert not list(output.iterdir())


@pytest.mark.parametrize("failure, expected", [
    ("timeout", SandboxStatus.TIMEOUT), ("oom", SandboxStatus.OUT_OF_MEMORY),
    ("ordinary", SandboxStatus.COMPLETED),
])
def test_failure_status_and_cleanup(docker, tmp_path, failure, expected):
    repo, calls, base = docker

    def execute(argv, *, timeout):
        if argv[1] == "exec":
            calls.append((argv, timeout))
            if failure == "timeout":
                raise TimeoutExpired(argv, timeout)
            return CompletedProcess(argv, 137, "", "")
        if argv[1] == "inspect":
            return CompletedProcess(argv, 0, json.dumps(docker_state(exit_code=137, oom=failure == "oom")), "")
        return base(argv, timeout=timeout)

    result = SandboxRunner(execute=execute).run(["python", "-m", "pytest"], repo, tmp_path / "artifacts",
                                                timeout_s=3)
    assert result.status is expected
    assert result.returncode == (None if failure == "timeout" else 137)
    assert calls[-1][0][1:3] == ["rm", "--force"]
    assert 0 < next(timeout for argv, timeout in calls if argv[1] == "exec") <= 3


def test_docker_start_failure_is_infrastructure_error_and_cleans_up(docker, tmp_path):
    repo, calls, base = docker

    def execute(argv, *, timeout):
        if argv[1] == "start":
            return CompletedProcess(argv, 1, "", "daemon: startup rejected")
        return base(argv, timeout=timeout)

    output = tmp_path / "artifacts"
    with pytest.raises(SandboxError, match="Docker start failed.*startup rejected"):
        SandboxRunner(execute=execute).run(["pytest"], repo, output, artifacts=["test.xml"])
    assert not (output / "test.xml").exists()
    assert calls[-1][0][1:3] == ["rm", "--force"]


def test_pytest_exit_one_uses_the_container_exit_code(docker, tmp_path):
    repo, _, base = docker

    def execute(argv, *, timeout):
        if argv[1] == "exec":
            return CompletedProcess(argv, 1, "", "")
        return base(argv, timeout=timeout)

    result = SandboxRunner(execute=execute).run(["pytest"], repo, tmp_path / "artifacts")
    assert result.status is SandboxStatus.COMPLETED
    assert result.returncode == 1


def test_docker_client_does_not_inherit_host_configuration(monkeypatch, tmp_path):
    host_config = tmp_path / "host-config"
    host_config.mkdir()
    (host_config / "config.json").write_text('{"proxies":{"default":{"httpProxy":"http://proxy-test.invalid"}}}')
    monkeypatch.setenv("DOCKER_CONFIG", str(host_config))
    monkeypatch.setenv("DOCKER_CONTEXT", "custom")
    monkeypatch.setenv("DOCKER_HOST", "unix:///run/user/1000/docker.sock")
    monkeypatch.setenv("HTTP_PROXY", "http://proxy-test.invalid")
    monkeypatch.setenv("TEST_TOKEN", "sentinel")
    used_config = []

    def execute(argv, *, timeout, env, **kwargs):
        assert env["DOCKER_HOST"] == "unix:///run/user/1000/docker.sock"
        assert "DOCKER_CONTEXT" not in env
        assert "HTTP_PROXY" not in env
        assert "TEST_TOKEN" not in env
        config = Path(env["DOCKER_CONFIG"])
        assert config != host_config
        assert not list(config.iterdir())
        used_config.append(config)
        return CompletedProcess(argv, 0, "", "")

    monkeypatch.setattr("mergelens.runner._bounded_command", execute)
    _execute(["docker", "ps"], timeout=1)
    assert used_config and not used_config[0].exists()


def test_docker_client_refuses_nonlocal_endpoints(monkeypatch):
    monkeypatch.setenv("DOCKER_HOST", "tcp://daemon.invalid:2376")
    monkeypatch.setattr("mergelens.runner._bounded_command", lambda *args, **kwargs: pytest.fail("Docker invoked"))
    with pytest.raises(SandboxError, match="local Unix socket"):
        _execute(["docker", "ps"], timeout=1)


def test_socket_inode_is_refused_before_mount(docker, tmp_path, monkeypatch):
    from types import SimpleNamespace

    repo, calls, execute = docker
    suspect = repo / "nested" / "check.sock"
    suspect.parent.mkdir()
    suspect.touch()
    original = os.stat

    def checked_stat(path, *args, **kwargs):
        if path == suspect.name:
            return SimpleNamespace(st_mode=stat.S_IFSOCK)
        return original(path, *args, **kwargs)

    monkeypatch.setattr("mergelens.runner.os.stat", checked_stat)
    with pytest.raises(SandboxError, match=r"special file.*check\.sock"):
        SandboxRunner(execute=execute).run(["pytest"], repo, tmp_path / "artifacts")
    assert calls == []


@pytest.mark.parametrize("command", [["git", "--version"], ["coverage", "--version"]])
def test_allows_declared_executables(docker, tmp_path, command):
    repo, calls, execute = docker
    SandboxRunner(execute=execute).run(command, repo, tmp_path / "artifacts")
    argv = next(argv for argv, _ in calls if argv[1] == "exec")
    assert argv[5:] == command


@pytest.mark.parametrize("name", ["../escaped", "nested/file", "/absolute"])
def test_refuses_unsafe_artifact_names(docker, tmp_path, name):
    repo, _, _ = docker

    def unreachable(*args, **kwargs):
        pytest.fail("Docker invoked with an invalid artifact name")

    with pytest.raises(ValueError, match="artifact"):
        SandboxRunner(execute=unreachable).run(["pytest"], repo, tmp_path / "artifacts", artifacts=[name])


def test_rejects_output_inside_repository(docker, monkeypatch):
    repo, calls, execute = docker
    monkeypatch.setattr("mergelens.runner._stage_repository",
                        lambda *args: pytest.fail("staging must not start inside the repository"))
    with pytest.raises(ValueError, match="outside"):
        SandboxRunner(execute=execute).run(["pytest"], repo, repo / "artifacts")
    assert calls == []


def test_rejects_ambiguous_bind_paths(docker, tmp_path):
    _, calls, execute = docker
    repo = tmp_path / "repo,with-comma"
    repo.mkdir()
    with pytest.raises(ValueError, match="commas or quotes"):
        SandboxRunner(execute=execute).run(["pytest"], repo, tmp_path / "artifacts")
    assert calls == []


@pytest.mark.skipif(os.name != "posix", reason="requires POSIX pipes")
def test_caps_combined_client_capture(monkeypatch):
    from mergelens import runner

    monkeypatch.setattr(runner, "MAX_CAPTURE_BYTES", 40)
    command = [sys.executable, "-c", "import os; os.write(1, b'x' * 24); os.write(2, b'y' * 24)"]
    with pytest.raises(SandboxError, match="output exceeds"):
        runner._bounded_command(command, timeout=3, env=os.environ.copy())


def test_inputs_are_bounded_and_mounted_as_private_read_only_copies(docker, tmp_path, monkeypatch):
    repo, calls, execute = docker
    source = tmp_path / "input.txt"
    source.write_bytes(b"ok")
    output = tmp_path / "outputs"

    def check_inputs(argv, *, timeout):
        if argv[1] == "create":
            bind = next(arg for arg in argv if "dst=/inputs" in arg)
            assert bind.endswith(",dst=/inputs,readonly,bind-recursive=disabled")
            staging = Path(bind.split("src=", 1)[1].split(",dst=", 1)[0])
            assert staging != source.parent
            assert (staging / "input.txt").read_bytes() == b"ok"
        return execute(argv, timeout=timeout)

    runner = SandboxRunner(execute=check_inputs)
    runner.run(["pytest"], repo, output, inputs={"input.txt": source})
    exec_calls = [argv for argv, _ in calls if argv[1] == "exec"]
    assert [argv[3] for argv in exec_calls] == ["/inputs", "/repo"]
    assert exec_calls[0][-1] == "input.txt"
    calls.clear()
    monkeypatch.setattr("mergelens.runner.MAX_ARTIFACT_BYTES", 1)
    with pytest.raises(SandboxError, match="inputs exceed"):
        runner.run(["pytest"], repo, tmp_path / "oversized", inputs={"input.txt": source})
    assert not calls


@pytest.mark.skipif(os.name != "posix", reason="requires POSIX file links")
@pytest.mark.parametrize("kind", ["symbolic", "hard"])
def test_artifact_reader_refuses_links(tmp_path, kind):
    from subprocess import run

    from mergelens.runner import _EXPORT_ARTIFACT

    original = tmp_path / "original.txt"
    original.write_bytes(b"toy")
    linked = tmp_path / "linked.txt"
    if kind == "symbolic":
        linked.symlink_to(original)
    else:
        os.link(original, linked)
    result = run([sys.executable, "-c", _EXPORT_ARTIFACT, linked.name, "30"],
                 cwd=tmp_path, capture_output=True, timeout=5)
    assert result.returncode != 0
    assert not result.stdout


def test_rejects_artifact_over_total_budget(docker, tmp_path, monkeypatch):
    repo, calls, execute = docker
    monkeypatch.setattr("mergelens.runner.MAX_ARTIFACT_BYTES", 10)
    outputs = tmp_path / "artifacts"
    with pytest.raises(SandboxError, match="artifact.*exceeds"):
        SandboxRunner(execute=execute).run(["pytest"], repo, outputs, artifacts=["first", "second"])
    assert not (outputs / "first").exists()
    assert calls[-1][0][1:3] == ["rm", "--force"]


def test_exports_coverage_sized_artifact_within_explicit_transfer_budgets(docker, tmp_path):
    from mergelens.runner import MAX_ARTIFACT_BYTES, MAX_CAPTURE_BYTES

    repo, calls, execute = docker
    payload = b"coverage" * 700_000
    encoded = base64.b64encode(payload).decode("ascii") + "\n"

    def export_coverage(argv, *, timeout):
        if argv[1:3] == ["exec", "--workdir"] and argv[3] == "/scratch":
            return CompletedProcess(argv, 0, encoded, "")
        return execute(argv, timeout=timeout)

    assert MAX_ARTIFACT_BYTES >= len(payload)
    assert MAX_CAPTURE_BYTES >= len(encoded.encode("ascii"))
    output = tmp_path / "coverage"

    SandboxRunner(execute=export_coverage).run(["pytest"], repo, output, artifacts=["coverage.json"])

    assert (output / "coverage.json").read_bytes() == payload
    assert calls[-1][0][1:3] == ["rm", "--force"]


@pytest.mark.parametrize(("limit", "detail"), [("MAX_CHECKOUT_BYTES", "byte"), ("MAX_CHECKOUT_ENTRIES", "entry")])
def test_rejects_checkout_over_snapshot_budget(docker, tmp_path, monkeypatch, limit, detail):
    repo, calls, execute = docker
    (repo / "first.txt").write_text("one")
    (repo / "second.txt").write_text("two")
    monkeypatch.setattr(f"mergelens.runner.{limit}", 1)
    output = tmp_path / "output"
    with pytest.raises(SandboxError, match=f"snapshot {detail} budget"):
        SandboxRunner(execute=execute).run(["pytest"], repo, output)
    assert not list(output.iterdir())
    assert not calls


def test_expired_deadline_does_not_start_container(docker, tmp_path, monkeypatch):
    repo, calls, execute = docker
    ticks = iter((0, 1, 4))
    monkeypatch.setattr("mergelens.runner.time.monotonic", lambda: next(ticks, 4))
    result = SandboxRunner(execute=execute).run(["pytest"], repo, tmp_path / "output", timeout_s=3)
    assert result.status is SandboxStatus.TIMEOUT
    assert [argv[1] for argv, _ in calls] == ["create", "rm"]
    assert calls[0][1] == 2


@pytest.mark.parametrize("failure", ["daemon busy", "timeout"])
def test_cleanup_failure_is_reported(docker, tmp_path, failure):
    repo, _, execute = docker

    def fail_cleanup(argv, *, timeout):
        if argv[1] == "rm":
            if failure == "timeout":
                raise TimeoutExpired(argv, timeout)
            return CompletedProcess(argv, 1, "", failure)
        return execute(argv, timeout=timeout)

    with pytest.raises(SandboxError, match="Docker cleanup"):
        SandboxRunner(execute=fail_cleanup).run(["pytest"], repo, tmp_path / "output")


@pytest.mark.sandbox
def test_live_sandbox_contract(tmp_path, monkeypatch):
    from shutil import copytree

    repo = tmp_path / "toy"
    copytree(Path(__file__).parent / "fixtures" / "toy", repo)
    canary = repo / "read-only-canary.txt"
    canary.write_text("unchanged")
    canary.chmod(0o666)
    monkeypatch.setenv("MERGELENS_PRIVATE_TEST", "host-only")
    monkeypatch.setenv("TEST_TOKEN", "host-only")
    config = tmp_path / "docker-client"
    config.mkdir()
    (config / "config.json").write_text('{"proxies":{"default":{"httpProxy":"http://proxy-test.invalid"}}}')
    monkeypatch.setenv("DOCKER_CONFIG", str(config))
    result = SandboxRunner().run(
        ["pytest", "-q", "sandbox_checks.py::test_contract", "-p", "no:cacheprovider"],
        repo, tmp_path / "artifacts",
    )
    assert result.status is SandboxStatus.COMPLETED
    assert result.returncode == 0, result.stdout + result.stderr


@pytest.mark.sandbox
def test_live_timeout(tmp_path):
    repo = Path(__file__).parent / "fixtures" / "toy"
    result = SandboxRunner().run(
        ["pytest", "-q", "sandbox_checks.py::test_wait", "-p", "no:cacheprovider"],
        repo, tmp_path / "artifacts", timeout_s=5,
    )
    assert result.status is SandboxStatus.TIMEOUT


@pytest.mark.sandbox
def test_live_out_of_memory(tmp_path):
    repo = Path(__file__).parent / "fixtures" / "toy"
    result = SandboxRunner().run(
        ["pytest", "-q", "sandbox_checks.py::test_allocate", "-p", "no:cacheprovider"],
        repo, tmp_path / "artifacts", timeout_s=180,
    )
    assert result.status is SandboxStatus.OUT_OF_MEMORY
