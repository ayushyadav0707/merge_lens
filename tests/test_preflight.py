import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

from mergelens.runner import SandboxRunner


def probe(monkeypatch, tmp_path, *, healthy=True, docker_desktop=False):
    from scripts import preflight

    gib = 1024**3
    root = tmp_path / "docker-data"
    root.mkdir()
    calls = []
    dials = []

    def docker(argv, *, timeout):
        calls.append(argv)
        if argv == ["docker", "--version"]:
            return subprocess.CompletedProcess(argv, 0, "Docker version 29.1.3\n", "")
        assert argv[:3] == ["docker", "info", "--format"]
        if not healthy:
            return subprocess.CompletedProcess(argv, 1, "", "Cannot connect to daemon")
        system = "Docker Desktop" if docker_desktop else "Ubuntu"
        return subprocess.CompletedProcess(argv, 0, f"29.1.3\t{root}\t4\t{8*gib}\t{system}\n", "")

    def uv(argv, **kwargs):
        assert argv[:3] == ["uv", "python", "list"]
        assert "--offline" in argv
        installations = [
            {"implementation": "cpython", "version": "3.12.16", "path": "/usr/bin/python3.12" if healthy else None},
            {"implementation": "cpython", "version": "3.11.12", "path": "/usr/bin/python3.11"},
        ]
        return subprocess.CompletedProcess(argv, 0, json.dumps(installations), "")

    class TCPProbe:
        timeout = None

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def settimeout(self, seconds):
            assert 0 < seconds <= 5
            self.timeout = seconds

        def connect(self, endpoint):
            dials.append((endpoint, self.timeout))
            if not healthy:
                raise TimeoutError("test timeout")

    def disk_usage(path):
        path = Path(path)
        if docker_desktop:
            assert path != root
        return SimpleNamespace(free=(12 if healthy else 1) * gib)

    monkeypatch.setattr(preflight, "SandboxRunner", lambda: SandboxRunner(execute=docker))
    monkeypatch.setattr(preflight, "usable_cpus", lambda: 4 if healthy else 1)
    monkeypatch.setattr(preflight, "host_memory", lambda: (8 if healthy else 2) * gib)
    monkeypatch.setattr(preflight, "disk_usage", disk_usage)
    monkeypatch.setattr(preflight.subprocess, "run", uv)
    monkeypatch.setattr(preflight.socket, "socket", lambda *_: TCPProbe())
    return preflight, root, calls, dials


def test_preflight_reports_all_local_resources_and_attempts_one_connection(monkeypatch, tmp_path, capsys):
    preflight, root, calls, dials = probe(monkeypatch, tmp_path)
    assert preflight.main() == 0
    output = capsys.readouterr().out
    for detail in (
        "Docker version 29.1.3", "Docker daemon: reachable", "CPU: 4", "RAM: 8.00 GiB",
        "Repository filesystem: 12.00 GiB free", f"Docker data root ({root}): 12.00 GiB free",
        "3.11.12", "3.12.16", "Outbound TCP: reachable",
    ):
        assert detail in output
    assert output.splitlines()[-1] == "READY"
    assert len(calls) == 2
    assert len(dials) == 1


def test_preflight_collects_reasons_when_checks_fail(monkeypatch, tmp_path, capsys):
    preflight, _, _, dials = probe(monkeypatch, tmp_path, healthy=False)
    assert preflight.main() == 1
    lines = capsys.readouterr().out.splitlines()
    assert any("3.12.16" in line and "catalog" in line.lower() for line in lines)
    assert any("Docker data root: unavailable" in line for line in lines)
    assert lines[-1].startswith("NOT READY")
    for detail in ("Docker daemon", "CPU", "RAM", "repository disk", "installed CPython", "outbound TCP"):
        assert detail in lines[-1]
    assert len(dials) == 1


def test_preflight_does_not_use_wsl_filesystem_for_docker_desktop_data_root(monkeypatch, tmp_path, capsys):
    preflight, root, _, dials = probe(monkeypatch, tmp_path, docker_desktop=True)
    assert preflight.main() == 1
    lines = capsys.readouterr().out.splitlines()
    assert any(str(root) in line and "Docker Desktop" in line for line in lines)
    assert lines[-1].startswith("NOT READY")
    assert "Docker data root" in lines[-1]
    assert len(dials) == 1


def test_preflight_sets_three_second_timeout_before_connect(monkeypatch, tmp_path):
    preflight, _, _, dials = probe(monkeypatch, tmp_path)
    assert preflight.outbound_reachable()
    assert dials == [(preflight.PROBE_ADDRESS, 3)]
