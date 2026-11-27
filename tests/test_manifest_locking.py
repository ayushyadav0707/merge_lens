from dataclasses import replace

import pytest


@pytest.fixture
def manifest_with_nonblocking_locks(tmp_path, monkeypatch):
    fcntl = pytest.importorskip("fcntl")
    from mergelens.bench import manifest

    path = tmp_path / "cases.jsonl"
    case = manifest.CaseRecord(
        "case-1", "toy", "revision", "toy", "fixed", "buggy", "3.11", "lock", "image",
        True, 1, 0, 0, 1, "accepted", None,
    )
    manifest.append_case(path, case)

    # Surface contention immediately while an independent handle holds the lock.
    def try_flock(fd, mode):
        fcntl.flock(fd, mode | fcntl.LOCK_NB)

    monkeypatch.setattr(manifest, "flock", try_flock)
    return manifest, fcntl, path, case


@pytest.mark.parametrize("operation", ["read", "append"])
def test_manifest_respects_an_independently_held_file_lock(manifest_with_nonblocking_locks, operation):
    manifest, fcntl, path, case = manifest_with_nonblocking_locks
    next_case = replace(case, case_id="case-2")
    original = path.read_bytes()
    held_mode = fcntl.LOCK_EX if operation == "read" else fcntl.LOCK_SH
    with path.open("rb") as independently_opened:
        fcntl.flock(independently_opened.fileno(), held_mode)
        with pytest.raises(BlockingIOError):
            if operation == "read":
                manifest.read_manifest(path)
            else:
                manifest.append_case(path, next_case)
        assert path.read_bytes() == original

    manifest.append_case(path, next_case)
    assert manifest.read_manifest(path) == [case, next_case]


def test_manifest_read_can_share_an_independently_held_lock(manifest_with_nonblocking_locks):
    manifest, fcntl, path, case = manifest_with_nonblocking_locks
    next_case = replace(case, case_id="case-2")
    manifest.append_case(path, next_case)

    with path.open("rb") as independently_opened:
        fcntl.flock(independently_opened.fileno(), fcntl.LOCK_SH)
        assert manifest.read_manifest(path) == [case, next_case]
