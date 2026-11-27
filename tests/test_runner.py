import json
import stat
from pathlib import Path
from subprocess import CompletedProcess, TimeoutExpired

import pytest

from mergelens.runner import IMAGE, SandboxError, SandboxRunner, SandboxStatus, _execute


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


@pytest.fixture
def docker(tmp_path):
    repo = tmp_path / "repository"
    repo.mkdir()
    calls = []

    def execute(argv, *, timeout):
        calls.append((argv, timeout))
        output = "cid" if argv[1] == "create" else json.dumps(docker_state())
        if argv[1] == "create":
            scratch = next(arg for arg in argv if "dst=/scratch" in arg)
            Path(scratch.split("src=", 1)[1].split(",dst=", 1)[0], "test.xml").write_text("result")
        return CompletedProcess(argv, 0, output, "")

    return repo, calls, execute


def docker_state(*, status="exited", exit_code=0, oom=False, error=""):
    return {"Status": status, "ExitCode": exit_code, "OOMKilled": oom, "Error": error,
            "StartedAt": "2026-11-27T00:00:00Z" if status == "exited" else "0001-01-01T00:00:00Z"}


def test_docker_create_limits_and_copies_outputs(docker, tmp_path, monkeypatch):
    repo, calls, execute = docker
    monkeypatch.setenv("MERGELENS_PRIVATE_TEST", "secret-value")
    outputs = tmp_path / "artifacts"
    result = SandboxRunner(execute=execute).run(["pytest", "-q"], repo, outputs, artifacts=["test.xml"])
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
    repository_mount, scratch_mount = mounts
    assert repository_mount == f"type=bind,src={repo.resolve()},dst=/repo,readonly,bind-recursive=disabled"
    assert scratch_mount.startswith(f"type=bind,src={outputs.resolve()}")
    assert scratch_mount.endswith(",dst=/scratch,bind-recursive=disabled")
    scratch = Path(scratch_mount.removeprefix("type=bind,src=").split(",dst=", 1)[0])
    assert scratch.parent == outputs.resolve()
    assert not any(arg.startswith(("-v", "--volume", "--tmpfs", "--device")) for arg in options)
    assert argv[argv.index("--log-driver") + 1] == "local"
    assert "max-file=1" in argv and "compress=false" in argv
    assert "--read-only" in argv
    assert argv[argv.index("--cap-drop") + 1] == "ALL"
    assert argv[argv.index("--security-opt") + 1] == "no-new-privileges"
    assert argv[argv.index("--pids-limit") + 1] == "256"
    assert all("secret-value" not in item and "MERGELENS_PRIVATE_TEST" not in item for item in argv)
    assert all("=" in argv[i + 1] for i, item in enumerate(argv) if item == "--env")
    assert calls[-1][0][1:3] == ["rm", "--force"]
    assert (outputs / "test.xml").read_text() == "result"


@pytest.mark.parametrize("failure, expected", [
    ("timeout", SandboxStatus.TIMEOUT), ("oom", SandboxStatus.OUT_OF_MEMORY),
    ("ordinary", SandboxStatus.COMPLETED),
])
def test_failure_status_and_cleanup(docker, tmp_path, failure, expected):
    repo, calls, base = docker

    def execute(argv, *, timeout):
        if argv[1] == "start":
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
    assert 0 < next(timeout for argv, timeout in calls if argv[1] == "start") <= 3


@pytest.mark.parametrize(("status", "error"), [("created", ""), ("exited", "daemon: startup rejected")])
def test_docker_start_failure_is_infrastructure_error_and_cleans_up(docker, tmp_path, status, error):
    repo, calls, base = docker

    def execute(argv, *, timeout):
        if argv[1] == "start":
            return CompletedProcess(argv, 1, "", "daemon: startup rejected")
        if argv[1] == "inspect":
            return CompletedProcess(argv, 0, json.dumps(docker_state(status=status, exit_code=1, error=error)), "")
        return base(argv, timeout=timeout)

    output = tmp_path / "artifacts"
    with pytest.raises(SandboxError, match="Docker start failed.*startup rejected"):
        SandboxRunner(execute=execute).run(["pytest"], repo, output, artifacts=["test.xml"])
    assert not (output / "test.xml").exists()
    assert calls[-1][0][1:3] == ["rm", "--force"]


def test_pytest_exit_one_uses_the_container_exit_code(docker, tmp_path):
    repo, _, base = docker

    def execute(argv, *, timeout):
        if argv[1] == "inspect":
            return CompletedProcess(argv, 0, json.dumps(docker_state(exit_code=1)), "")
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

    monkeypatch.setattr("mergelens.runner.subprocess.run", execute)
    _execute(["docker", "ps"], timeout=1)
    assert used_config and not used_config[0].exists()


def test_docker_client_refuses_nonlocal_endpoints(monkeypatch):
    monkeypatch.setenv("DOCKER_HOST", "tcp://daemon.invalid:2376")
    monkeypatch.setattr("mergelens.runner.subprocess.run", lambda *args, **kwargs: pytest.fail("Docker invoked"))
    with pytest.raises(SandboxError, match="local Unix socket"):
        _execute(["docker", "ps"], timeout=1)


def test_socket_inode_is_refused_before_mount(docker, tmp_path, monkeypatch):
    from types import SimpleNamespace

    repo, calls, execute = docker
    suspect = repo / "nested" / "check.sock"
    suspect.parent.mkdir()
    suspect.touch()
    original = Path.lstat

    def lstat(path):
        if path == suspect:
            return SimpleNamespace(st_mode=stat.S_IFSOCK)
        return original(path)

    monkeypatch.setattr(Path, "lstat", lstat)
    with pytest.raises(SandboxError, match=r"special file.*check\.sock"):
        SandboxRunner(execute=execute).run(["pytest"], repo, tmp_path / "artifacts")
    assert calls == []


@pytest.mark.parametrize("command", [["git", "--version"], ["coverage", "--version"]])
def test_allows_declared_executables(docker, tmp_path, command):
    repo, calls, execute = docker
    SandboxRunner(execute=execute).run(command, repo, tmp_path / "artifacts")
    argv = calls[0][0]
    assert argv[argv.index("--entrypoint") + 1] == command[0]


@pytest.mark.parametrize("name", ["../escaped", "nested/file", "/absolute"])
def test_refuses_unsafe_artifact_names(docker, tmp_path, name):
    repo, calls, execute = docker
    with pytest.raises(ValueError, match="artifact"):
        SandboxRunner(execute=execute).run(["pytest"], repo, tmp_path / "artifacts", artifacts=[name])
    assert calls == []


def test_rejects_output_inside_repository(docker):
    repo, calls, execute = docker
    with pytest.raises(ValueError, match="outside"):
        SandboxRunner(execute=execute).run(["pytest"], repo, repo / "artifacts")
    assert calls == []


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
