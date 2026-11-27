"""Execute project code in the offline Docker sandbox."""

import json
import os
import re
import shutil
import stat
import subprocess
import time
import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from tempfile import TemporaryDirectory

IMAGE = "mergelens-base:py311"
CONTAINER_LABEL = "org.mergelens.sandbox=1"
CASE_TIMEOUT = 30 * 60
_DOCKER_TIMEOUT = 30
_CLIENT_CACHE = Path(__file__).resolve().parents[2] / ".pytest_cache"
_DEFAULT_DOCKER_HOST = "unix:///var/run/docker.sock"
_ALLOWLIST = {"pytest", "coverage", "python", "git"}
_ARTIFACT = re.compile(r"[A-Za-z0-9_.-]+")
_MODULE = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*")


class SandboxStatus(Enum):
    COMPLETED = "completed"
    TIMEOUT = "timeout"
    OUT_OF_MEMORY = "out of memory"


class SandboxError(RuntimeError):
    """Docker or the runner could not complete the sandbox operation."""


@dataclass(frozen=True)
class SandboxResult:
    status: SandboxStatus
    returncode: int | None
    stdout: str
    stderr: str


def _execute(argv: list[str], *, timeout: float) -> subprocess.CompletedProcess[str]:
    """Use an empty client config and a daemon on the same filesystem."""
    host = os.environ.get("DOCKER_HOST") or _DEFAULT_DOCKER_HOST
    if not host.startswith("unix:///") or host == "unix:///" or any(char in host for char in "\0\r\n"):
        raise SandboxError("Docker must use a local Unix socket")

    # Docker create injects proxy values from its client config, even with --network none.
    env = {name: os.environ[name] for name in ("PATH", "SYSTEMROOT") if name in os.environ}
    _CLIENT_CACHE.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=_CLIENT_CACHE, prefix="docker-client-") as config:
        env.update(DOCKER_CONFIG=config, DOCKER_HOST=host)
        return subprocess.run(argv, timeout=timeout, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, env=env)


def _check_repository(repository: Path) -> None:
    def unreadable(error: OSError) -> None:
        raise error

    try:
        for directory, subdirectories, files in os.walk(repository, onerror=unreadable):
            for name in (*subdirectories, *files):
                path = Path(directory) / name
                mode = path.lstat().st_mode
                if not (stat.S_ISREG(mode) or stat.S_ISDIR(mode) or stat.S_ISLNK(mode)):
                    raise SandboxError(f"repository contains a special file: {path.relative_to(repository)}")
    except OSError as error:
        raise SandboxError(f"could not inspect the repository mount: {error}") from error


def _copy_artifact(source: Path, destination: Path) -> None:
    """Copy a regular, single-link result without following container-created links."""
    metadata = source.lstat()
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        raise SandboxError(f"artifact {source.name!r} is not a regular single-link file")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(source, flags), "rb") as stream:
        metadata = os.fstat(stream.fileno())
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
            raise SandboxError(f"artifact {source.name!r} is not a regular single-link file")
        with destination.open("xb") as output:
            shutil.copyfileobj(stream, output)


class SandboxRunner:
    """Create, start, inspect and remove one container for each allowlisted invocation."""

    def __init__(self, *, execute: Callable[..., subprocess.CompletedProcess[str]] = _execute):
        self._execute = execute

    def _docker(self, *args: str, timeout: float = _DOCKER_TIMEOUT) -> subprocess.CompletedProcess[str]:
        try:
            return self._execute(["docker", *args], timeout=timeout)
        except OSError as error:
            raise SandboxError(f"Docker unavailable: {error}") from error

    def image_id(self) -> str:
        result = self._docker("image", "inspect", "--format", "{{.Id}}", IMAGE)
        image_id = result.stdout.strip()
        if result.returncode or not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id):
            raise SandboxError(f"Local image {IMAGE} unavailable: {result.stderr.strip()}")
        return image_id

    def list_containers(self) -> list[str]:
        """Find MergeLens containers using the sandbox's daemon and client settings."""
        result = self._docker("ps", "-a", "--format", "{{.Names}}\t{{.Labels}}")
        if result.returncode:
            raise SandboxError(f"Docker container listing failed: {result.stderr.strip()}")
        names = []
        for line in result.stdout.splitlines():
            name, _, labels = line.partition("\t")
            if name.startswith("mergelens-") or CONTAINER_LABEL in labels.split(","):
                names.append(name)
        return names

    def run(
        self,
        command: Sequence[str],
        repository: Path,
        output_dir: Path,
        *,
        artifacts: Sequence[str] = (),
        inputs: Mapping[str, Path] | None = None,
        timeout_s: float = CASE_TIMEOUT,
        image: str = IMAGE,
    ) -> SandboxResult:
        if (
            isinstance(command, (str, bytes)) or not command
            or any(not isinstance(arg, str) or "\0" in arg for arg in command)
            or command[0] not in _ALLOWLIST
            or (command[0] == "python" and
                (len(command) < 3 or command[1] != "-m" or not _MODULE.fullmatch(command[2])))
        ):
            raise ValueError("command is outside the sandbox allowlist")
        if not (0 < timeout_s <= CASE_TIMEOUT):
            raise ValueError("timeout must be positive and at most 30 minutes")
        if image != IMAGE and not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
            raise ValueError("image must be the local MergeLens tag or an exact image ID")
        inputs = inputs or {}
        names = (*artifacts, *inputs)
        if len(set(names)) != len(names) or any(
            not _ARTIFACT.fullmatch(name) or name in {".", ".."} for name in names
        ):
            raise ValueError("invalid or duplicate artifact filename")
        repository = repository.resolve(strict=True)
        output_dir = output_dir.resolve()
        if not repository.is_dir() or output_dir.is_relative_to(repository):
            raise ValueError("output directory must be outside the mounted repository")
        if any(char in str(path) for path in (repository, output_dir) for char in (",", '"')):
            raise ValueError("Docker bind paths cannot contain commas or quotes")
        deadline = time.monotonic() + timeout_s
        _check_repository(repository)
        output_dir.mkdir(parents=True)

        with TemporaryDirectory(dir=output_dir, prefix="scratch-") as directory:
            scratch = Path(directory)
            # The container UID can write across both rootful and rootless bind mounts.
            scratch.chmod(0o1777)
            for name, source in inputs.items():
                target = scratch / name
                shutil.copyfile(source, target)
                target.chmod(0o644)
            result = self._run_container(command, repository, scratch, deadline, image)
            for name in artifacts:
                source = scratch / name
                if source.exists() or source.is_symlink():
                    _copy_artifact(source, output_dir / name)
        return result

    def _run_container(self, command, repository, scratch, deadline, image) -> SandboxResult:
        name = f"mergelens-{uuid.uuid4().hex}"
        created = False
        creating = False
        try:
            creating = True
            result = self._docker(
                "create", "--name", name, "--label", CONTAINER_LABEL, "--pull", "never",
                "--network", "none", "--cpus", "2", "--memory", "4g", "--memory-swap", "4g",
                "--user", "10001:10001", "--read-only", "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges", "--pids-limit", "256",
                "--log-driver", "local", "--log-opt", "max-size=2m", "--log-opt", "max-file=1",
                "--log-opt", "compress=false",
                "--mount", f"type=bind,src={repository},dst=/repo,readonly,bind-recursive=disabled",
                "--mount", f"type=bind,src={scratch},dst=/scratch,bind-recursive=disabled",
                "--workdir", "/repo",
                "--env", "HOME=/scratch", "--env", "TMPDIR=/scratch",
                "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "COVERAGE_FILE=/scratch/.coverage",
                "--entrypoint", command[0], image, *command[1:],
                timeout=min(_DOCKER_TIMEOUT, max(0.001, deadline - time.monotonic())),
            )
            creating = False
            if result.returncode:
                raise SandboxError(f"Docker create failed: {result.stderr.strip()}")
            created = True
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                return SandboxResult(SandboxStatus.TIMEOUT, None, "", "")
            result = self._docker("start", "--attach", name, timeout=remaining)
            return self._finished_result(name, result)
        except subprocess.TimeoutExpired:
            return SandboxResult(SandboxStatus.TIMEOUT, None, "", "")
        except SandboxError:
            creating = False
            raise
        finally:
            if created or creating:
                cleanup = self._docker("rm", "--force", name)
                if cleanup.returncode and "No such container" not in cleanup.stderr:
                    raise SandboxError(f"Docker cleanup failed for {name}: {cleanup.stderr.strip()}")

    def _finished_result(self, name: str, result: subprocess.CompletedProcess[str]) -> SandboxResult:
        inspect = self._docker("inspect", "--format", "{{json .State}}", name)
        if inspect.returncode:
            details = result.stderr.strip() or inspect.stderr.strip()
            raise SandboxError(f"Docker inspect failed: {details}")
        try:
            state = json.loads(inspect.stdout)
            status = state["Status"]
            exit_code = state["ExitCode"]
            oom = state["OOMKilled"]
            error = state["Error"]
            started_at = state["StartedAt"]
            if type(exit_code) is not int or type(oom) is not bool or not isinstance(started_at, str):
                raise ValueError("invalid container state fields")
        except (KeyError, TypeError, ValueError) as problem:
            raise SandboxError("Docker inspect returned invalid container state") from problem
        if (status != "exited" or error or not started_at or started_at.startswith("0001-01-01")
                or result.returncode not in (0, exit_code)):
            details = result.stderr.strip() or error or f"container status {status!r}"
            raise SandboxError(f"Docker start failed: {details}")
        outcome = SandboxStatus.OUT_OF_MEMORY if oom else SandboxStatus.COMPLETED
        return SandboxResult(outcome, exit_code, result.stdout, result.stderr)
