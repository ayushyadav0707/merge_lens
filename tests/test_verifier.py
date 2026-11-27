import shutil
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


def test_docker_listing_timeout_still_prints_final_verdict(tmp_path, monkeypatch, capsys):
    def successful(*args, **kwargs):
        return CompletedProcess(args, 0, b"", b"")

    def time_out(*args, **kwargs):
        raise TimeoutExpired(["docker", "ps"], 1)

    monkeypatch.setattr(verify_all, "ROOT", tmp_path)
    monkeypatch.setattr(verify_all, "MUTATIONS", ())
    monkeypatch.setattr(verify_all, "_run", successful)
    monkeypatch.setattr(verify_all, "_pytest", successful)
    monkeypatch.setattr(verify_all, "_snapshot", lambda path, dirty: path.mkdir())
    monkeypatch.setattr(verify_all.SandboxRunner, "list_containers", time_out)

    assert verify_all.main() == 1
    lines = capsys.readouterr().out.splitlines()
    assert "PASS git status clean" in lines
    assert lines[-1] == "NOT VERIFIED — no leftover MergeLens containers"
    assert sum(line.startswith(("VERIFIED", "NOT VERIFIED")) for line in lines) == 1
