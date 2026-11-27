"""Read-only host readiness checks for a future benchmark pilot."""

import json
import os
import re
import socket
import subprocess
from pathlib import Path
from shutil import disk_usage

from mergelens.runner import SandboxError, SandboxRunner

ROOT = Path(__file__).resolve().parents[1]
GIB = 1024**3
# Screening floors and their rationale are recorded in docs/decision-log.md.
MIN_CPUS = 2
MIN_HOST_RAM = 6 * GIB
MIN_DOCKER_RAM = 4 * GIB
MIN_REPO_DISK = 5 * GIB
MIN_DOCKER_DISK = 10 * GIB
MIN_CPYTHON = (3, 12)
PROBE_ADDRESS = ("1.1.1.1", 443)


def usable_cpus() -> int:
    return len(os.sched_getaffinity(0))


def host_memory() -> int:
    for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
        name, _, value = line.partition(":")
        if name == "MemTotal":
            return int(value.split()[0]) * 1024
    raise ValueError("MemTotal is unavailable")


def uv_pythons() -> tuple[set[tuple[str, str]], set[tuple[str, str]]]:
    result = subprocess.run(
        ["uv", "python", "list", "--offline", "--no-config", "--output-format", "json"],
        check=True, capture_output=True, text=True, timeout=5,
    )
    installed, catalog = set(), set()
    for interpreter in json.loads(result.stdout):
        name, version = interpreter["implementation"], interpreter["version"]
        if not isinstance(name, str) or not isinstance(version, str):
            raise ValueError("invalid uv interpreter metadata")
        target = installed if interpreter["path"] else catalog
        target.add((name, version))
    return installed, catalog - installed


def supported_python(implementation: str, version: str) -> bool:
    if implementation != "cpython":
        return False
    number = re.fullmatch(r"(\d+)\.(\d+)\.\d+", version)
    return number is not None and tuple(map(int, number.groups())) >= MIN_CPYTHON


def outbound_reachable() -> bool:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as connection:
            connection.settimeout(3)
            connection.connect(PROBE_ADDRESS)
    except OSError:
        return False
    return True


def main() -> int:
    reasons = []

    def show(label: str, value: str, reason: str | None = None) -> None:
        print(f"{label}: {value}")
        if reason:
            reasons.append(reason)

    def capacity(label: str, value: int, minimum: int, reason: str, *, disk: bool = False) -> None:
        size = f"{value / GIB:.2f} GiB" + (" free" if disk else "")
        show(label, size, f"{reason} requires {minimum / GIB:g} GiB" if value < minimum else None)

    def disk_space(label: str, path: Path, minimum: int, reason: str) -> None:
        try:
            available = disk_usage(path).free
        except OSError as error:
            show(label, f"unavailable ({error.strerror})", f"{reason} free space unavailable")
        else:
            capacity(label, available, minimum, reason, disk=True)

    runner = SandboxRunner()
    try:
        show("Docker client", runner.docker_version())
    except (SandboxError, subprocess.TimeoutExpired) as error:
        show("Docker client", str(error), "Docker client unavailable")

    try:
        daemon = runner.daemon_info()
    except (SandboxError, subprocess.TimeoutExpired) as error:
        show("Docker daemon", f"unavailable ({error})", "Docker daemon unavailable")
        show("Docker data root", "unavailable")
    else:
        show("Docker daemon", f"reachable ({daemon.version}, {daemon.operating_system})")
        show("Docker CPU", str(daemon.cpus), f"Docker CPU requires {MIN_CPUS}" if daemon.cpus < MIN_CPUS else None)
        capacity("Docker RAM", daemon.memory_bytes, MIN_DOCKER_RAM, "Docker RAM")
        label = f"Docker data root ({daemon.data_root})"
        if "docker desktop" in daemon.operating_system.lower():
            show(label, "free space unavailable (Docker Desktop VM)", "Docker data root free space unavailable")
        else:
            disk_space(label, daemon.data_root, MIN_DOCKER_DISK, "Docker data root")

    try:
        cpus = usable_cpus()
    except (AttributeError, OSError) as error:
        show("CPU", f"unavailable ({error})", "host CPU count unavailable")
    else:
        show("CPU", str(cpus), f"host CPU requires {MIN_CPUS}" if cpus < MIN_CPUS else None)
    try:
        memory = host_memory()
    except (OSError, ValueError, IndexError) as error:
        show("RAM", f"unavailable ({error})", "host RAM unavailable")
    else:
        capacity("RAM", memory, MIN_HOST_RAM, "host RAM")
    disk_space("Repository filesystem", ROOT, MIN_REPO_DISK, "repository disk")

    try:
        installed, catalog = uv_pythons()
    except (OSError, subprocess.SubprocessError, ValueError, TypeError, KeyError):
        show("uv Python versions", "unavailable", "uv offline Python inventory unavailable")
    else:
        def versions(entries: set[tuple[str, str]]) -> str:
            return ", ".join(f"{name} {version}" for name, version in sorted(entries)) or "none"

        minimum = ".".join(map(str, MIN_CPYTHON))
        reason = None if any(supported_python(*entry) for entry in installed) else f"installed CPython {minimum}+ required"
        show("uv Python installed", versions(installed), reason)
        show("uv Python catalog (downloads would be required)", versions(catalog))

    network = outbound_reachable()
    address, port = PROBE_ADDRESS
    show("Outbound TCP", f"{'reachable' if network else 'unreachable'} ({address}:{port})",
         None if network else "outbound TCP probe failed")

    print(f"NOT READY — {' | '.join(reasons)}" if reasons else "READY")
    return int(bool(reasons))


if __name__ == "__main__":
    raise SystemExit(main())
