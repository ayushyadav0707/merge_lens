"""Execute project code in the offline Docker sandbox."""

import base64
import binascii
import json
import os
import re
import selectors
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
MAX_CAPTURE_BYTES = 12 * 1024**2
MAX_ARTIFACT_BYTES = 8 * 1024**2
MAX_CHECKOUT_BYTES = 64 * 1024**2
MAX_CHECKOUT_ENTRIES = 8192
SCRATCH_BYTES = 64 * 1024**2
_DOCKER_TIMEOUT = 30
_CLIENT_CACHE = Path(__file__).resolve().parents[2] / ".pytest_cache"
_DEFAULT_DOCKER_HOST = "unix:///var/run/docker.sock"
_ALLOWLIST = {"pytest", "coverage", "python", "git"}
_ARTIFACT = re.compile(r"[A-Za-z0-9_.-]+")
_MODULE = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*")
_PYTHON = "/usr/local/bin/python"
_COPY_INPUTS = """
from pathlib import Path
from shutil import copyfile
import sys

for name in sys.argv[1:]:
    copyfile(Path("/inputs") / name, Path("/scratch") / name)
"""
_EXPORT_ARTIFACT = """
from base64 import b64encode
import os
import stat
import sys

name, last = sys.argv[1:]
limit = int(last)
try:
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
except FileNotFoundError:
    sys.exit(0)
with os.fdopen(fd, "rb") as stream:
    metadata = os.fstat(stream.fileno())
    if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
        sys.exit("artifact must be a regular single-link file")
    contents = stream.read(limit + 1)
    if len(contents) > limit:
        sys.exit("artifact exceeds remaining export budget")
print(b64encode(contents).decode("ascii"))
"""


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


@dataclass(frozen=True)
class DockerDaemonInfo:
    version: str
    data_root: Path
    cpus: int
    memory_bytes: int
    operating_system: str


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
        return _bounded_command(argv, timeout=timeout, env=env)


def _bounded_command(argv: list[str], *, timeout: float, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    deadline = time.monotonic() + timeout
    with subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, env=env) as process:
        buffers = (bytearray(), bytearray())
        remaining_bytes = MAX_CAPTURE_BYTES
        try:
            with selectors.DefaultSelector() as selector:
                selector.register(process.stdout, selectors.EVENT_READ, buffers[0])
                selector.register(process.stderr, selectors.EVENT_READ, buffers[1])
                while selector.get_map():
                    events = selector.select(_remaining(deadline))
                    if not events:
                        raise subprocess.TimeoutExpired(argv, timeout)
                    for key, _ in events:
                        chunk = os.read(key.fd, min(65536, remaining_bytes + 1))
                        if not chunk:
                            selector.unregister(key.fileobj)
                            continue
                        if len(chunk) > remaining_bytes:
                            raise SandboxError(f"Docker client output exceeds {MAX_CAPTURE_BYTES} bytes")
                        remaining_bytes -= len(chunk)
                        key.data.extend(chunk)
            code = process.wait(timeout=_remaining(deadline))
        except BaseException:
            process.kill()
            raise
    return subprocess.CompletedProcess(
        argv, code, *(buffer.decode("utf-8", errors="replace") for buffer in buffers),
    )


def _remaining(deadline: float) -> float:
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise subprocess.TimeoutExpired("sandbox operation", 0)
    return remaining


def _stage_repository(repository: Path, destination: Path) -> None:
    """Copy through directory descriptors before exposing a private read-only snapshot."""
    if os.name != "posix":
        raise SandboxError("sandbox staging requires POSIX directory descriptors")

    def unreadable(error: OSError) -> None:
        raise error

    try:
        destination.mkdir(mode=0o755)
        destination.chmod(0o755)
        walked = False
        bytes_left = MAX_CHECKOUT_BYTES
        entries_left = MAX_CHECKOUT_ENTRIES
        for directory, subdirectories, files, descriptor in os.fwalk(
            repository, onerror=unreadable, follow_symlinks=False,
        ):
            walked = True
            parent = destination / Path(directory).relative_to(repository)
            for name in (*subdirectories, *files):
                if entries_left == 0:
                    raise SandboxError("repository exceeds the snapshot entry budget")
                entries_left -= 1
                target = parent / name
                metadata = os.stat(name, dir_fd=descriptor, follow_symlinks=False)
                mode = metadata.st_mode
                if stat.S_ISLNK(mode):
                    target.symlink_to(os.readlink(name, dir_fd=descriptor))
                elif stat.S_ISDIR(mode):
                    target.mkdir()
                    target.chmod(0o755)
                elif stat.S_ISREG(mode):
                    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
                    with os.fdopen(os.open(name, flags, dir_fd=descriptor), "rb") as source:
                        current = os.fstat(source.fileno())
                        if not stat.S_ISREG(current.st_mode) or not os.path.samestat(metadata, current):
                            raise SandboxError(f"repository entry changed during staging: {target.name}")
                        with target.open("xb") as output:
                            while chunk := source.read(min(65536, bytes_left + 1)):
                                if len(chunk) > bytes_left:
                                    raise SandboxError("repository exceeds the snapshot byte budget")
                                bytes_left -= len(chunk)
                                output.write(chunk)
                    target.chmod((mode & 0o777) | 0o444)
                else:
                    raise SandboxError(f"repository contains a special file: {target.relative_to(destination)}")
        if not walked:
            raise SandboxError("repository root changed during staging")
    except OSError as error:
        raise SandboxError(f"could not stage the repository mount: {error}") from error


def _stage_inputs(inputs: Mapping[str, Path], destination: Path) -> None:
    destination.mkdir()
    destination.chmod(0o755)
    remaining = MAX_ARTIFACT_BYTES
    for name, source in inputs.items():
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(source, flags), "rb") as stream:
            if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
                raise SandboxError(f"sandbox input {name!r} must be a regular file")
            contents = stream.read(remaining + 1)
        if len(contents) > remaining:
            raise SandboxError("sandbox inputs exceed the transfer budget")
        remaining -= len(contents)
        target = destination / name
        target.write_bytes(contents)
        target.chmod(0o644)


class SandboxRunner:
    """Create, start, inspect and remove one container for each allowlisted invocation."""

    def __init__(self, *, execute: Callable[..., subprocess.CompletedProcess[str]] = _execute):
        self._execute = execute

    def _docker(self, *args: str, timeout: float = _DOCKER_TIMEOUT) -> subprocess.CompletedProcess[str]:
        try:
            return self._execute(["docker", *args], timeout=timeout)
        except OSError as error:
            raise SandboxError(f"Docker unavailable: {error}") from error

    def docker_version(self) -> str:
        """Report the local Docker client version without contacting the daemon."""
        result = self._docker("--version", timeout=5)
        version = result.stdout.strip()
        if result.returncode or not version:
            raise SandboxError("Docker client version unavailable")
        return version

    def daemon_info(self) -> DockerDaemonInfo:
        """Query readiness metadata using the same local daemon as the sandbox."""
        format_string = "{{.ServerVersion}}\t{{.DockerRootDir}}\t{{.NCPU}}\t{{.MemTotal}}\t{{.OperatingSystem}}"
        result = self._docker("info", "--format", format_string, timeout=5)
        if result.returncode:
            raise SandboxError("Docker daemon info unavailable")
        try:
            version, root, cpus, memory, system = result.stdout.strip().split("\t")
            data_root = Path(root)
            if not version or not data_root.is_absolute() or not system:
                raise ValueError("incomplete Docker daemon info")
            return DockerDaemonInfo(version, data_root, int(cpus), int(memory), system)
        except ValueError as error:
            raise SandboxError("invalid Docker daemon info") from error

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
        output_dir.mkdir(parents=True)

        with TemporaryDirectory(dir=output_dir, prefix="staged-") as directory:
            staging = Path(directory)
            checkout = staging / "repo"
            _stage_repository(repository, checkout)
            input_dir = staging / "inputs"
            if inputs:
                _stage_inputs(inputs, input_dir)
            result, exports = self._run_container(command, checkout, input_dir, inputs, artifacts, deadline, image)
            for name, contents in exports.items():
                with (output_dir / name).open("xb") as output:
                    output.write(contents)
        return result

    def _run_container(self, command, repository, input_dir, inputs, artifacts, deadline, image):
        name = f"mergelens-{uuid.uuid4().hex}"
        binds = ["--mount", f"type=bind,src={repository},dst=/repo,readonly,bind-recursive=disabled"]
        if inputs:
            binds.extend(("--mount", f"type=bind,src={input_dir},dst=/inputs,readonly,bind-recursive=disabled"))
        attempted_create = False
        try:
            create_timeout = min(_DOCKER_TIMEOUT, _remaining(deadline))
            attempted_create = True
            result = self._docker(
                "create", "--name", name, "--label", CONTAINER_LABEL, "--pull", "never",
                "--network", "none", "--cpus", "2", "--memory", "4g", "--memory-swap", "4g",
                "--user", "10001:10001", "--read-only", "--cap-drop", "ALL",
                "--security-opt", "no-new-privileges", "--pids-limit", "256",
                "--log-driver", "local", "--log-opt", "max-size=2m", "--log-opt", "max-file=1",
                "--log-opt", "compress=false",
                *binds,
                "--tmpfs", f"/scratch:rw,noexec,nosuid,nodev,size={SCRATCH_BYTES},nr_inodes=4096,mode=1777",
                "--workdir", "/repo",
                "--env", "HOME=/scratch", "--env", "TMPDIR=/scratch",
                "--env", "PYTHONDONTWRITEBYTECODE=1", "--env", "COVERAGE_FILE=/scratch/.coverage",
                "--entrypoint", _PYTHON, image, "-I", "-c", "import signal; signal.pause()",
                timeout=create_timeout,
            )
            if result.returncode:
                raise SandboxError(f"Docker create failed: {result.stderr.strip()}")
            start = self._docker("start", name, timeout=min(_DOCKER_TIMEOUT, _remaining(deadline)))
            if start.returncode:
                raise SandboxError(f"Docker start failed: {start.stderr.strip()}")
            if inputs:
                loaded = self._docker(
                    "exec", "--workdir", "/inputs", name, _PYTHON, "-I", "-c", _COPY_INPUTS, *inputs,
                    timeout=min(_DOCKER_TIMEOUT, _remaining(deadline)),
                )
                if loaded.returncode:
                    raise SandboxError(f"could not load sandbox inputs: {loaded.stderr.strip()}")
            result = self._docker("exec", "--workdir", "/repo", name, *command, timeout=_remaining(deadline))
            finished = self._finished_result(name, result, deadline)
            exports = self._export_artifacts(name, artifacts, deadline) if finished.status is SandboxStatus.COMPLETED else {}
            return finished, exports
        except subprocess.TimeoutExpired:
            return SandboxResult(SandboxStatus.TIMEOUT, None, "", ""), {}
        finally:
            if attempted_create:
                try:
                    cleanup = self._docker("rm", "--force", "--volumes", name)
                except subprocess.TimeoutExpired as error:
                    raise SandboxError(f"Docker cleanup timed out for {name}") from error
                if cleanup.returncode and "No such container" not in cleanup.stderr:
                    raise SandboxError(f"Docker cleanup failed for {name}: {cleanup.stderr.strip()}")

    def _finished_result(self, name: str, result: subprocess.CompletedProcess[str], deadline: float) -> SandboxResult:
        inspect = self._docker(
            "inspect", "--format", "{{json .State}}", name, timeout=min(_DOCKER_TIMEOUT, _remaining(deadline)),
        )
        if inspect.returncode:
            details = result.stderr.strip() or inspect.stderr.strip()
            raise SandboxError(f"Docker inspect failed: {details}")
        try:
            state = json.loads(inspect.stdout)
            status = state["Status"]
            oom = state["OOMKilled"]
            error = state["Error"]
            started_at = state["StartedAt"]
            if type(oom) is not bool or not isinstance(started_at, str):
                raise ValueError("invalid container state fields")
        except (KeyError, TypeError, ValueError) as problem:
            raise SandboxError("Docker inspect returned invalid container state") from problem
        if (status != "running" and not (status == "exited" and oom)) or error or (
            not started_at or started_at.startswith("0001-01-01")
        ):
            details = result.stderr.strip() or error or f"container status {status!r}"
            raise SandboxError(f"Docker execution failed: {details}")
        outcome = SandboxStatus.OUT_OF_MEMORY if oom else SandboxStatus.COMPLETED
        return SandboxResult(outcome, result.returncode, result.stdout, result.stderr)

    def _export_artifacts(self, name: str, artifacts: Sequence[str], deadline: float) -> dict[str, bytes]:
        exports = {}
        remaining = MAX_ARTIFACT_BYTES
        for artifact in artifacts:
            result = self._docker(
                "exec", "--workdir", "/scratch", name, _PYTHON, "-I", "-c",
                _EXPORT_ARTIFACT, artifact, str(remaining), timeout=min(_DOCKER_TIMEOUT, _remaining(deadline)),
            )
            if result.returncode:
                raise SandboxError(f"could not export artifact {artifact!r}: {result.stderr.strip()}")
            if result.stdout:
                try:
                    contents = base64.b64decode(result.stdout.strip(), validate=True)
                except (binascii.Error, ValueError) as error:
                    raise SandboxError(f"invalid export for artifact {artifact!r}") from error
                if len(contents) > remaining:
                    raise SandboxError(f"artifact {artifact!r} exceeds the remaining export budget")
                remaining -= len(contents)
                exports[artifact] = contents
        return exports
