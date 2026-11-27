import errno
import os
import re
import time
from pathlib import Path

import pytest


def test_contract():
    assert os.getuid() == 10001
    assert {path.name for path in Path("/sys/class/net").iterdir()} == {"lo"}
    assert "MERGELENS_PRIVATE_TEST" not in os.environ
    assert "TEST_TOKEN" not in os.environ
    assert not any(key.lower() in {"http_proxy", "https_proxy", "no_proxy", "all_proxy", "ftp_proxy"}
                   for key in os.environ)
    mount_points = [
        Path(re.sub(r"\\([0-7]{3})", lambda match: chr(int(match[1], 8)), line.split()[4]))
        for line in Path("/proc/self/mountinfo").read_text().splitlines()
    ]
    for root in (Path("/repo"), Path("/scratch")):
        assert [point for point in mount_points if point.is_relative_to(root)] == [root]
        assert not [path for path in root.rglob("*") if path.is_socket()]
    assert not [point for point in mount_points if point.is_socket()]
    assert not Path("/run/docker.sock").is_socket()
    assert not Path("/var/run/docker.sock").is_socket()
    with pytest.raises(OSError) as error:
        Path("/repo/read-only-canary.txt").write_text("blocked")
    assert error.value.errno == errno.EROFS
    Path("/scratch/probe.txt").write_text("writable")
    scratch = os.statvfs("/scratch")
    assert scratch.f_blocks * scratch.f_frsize == 64 * 1024**2
    assert scratch.f_files == 4096
    cgroup = Path("/sys/fs/cgroup")
    if (cgroup / "memory.max").exists():
        assert (cgroup / "memory.max").read_text().strip() == str(4 * 1024**3)
        quota, period = map(int, (cgroup / "cpu.max").read_text().split())
    else:
        assert (cgroup / "memory/memory.limit_in_bytes").read_text().strip() == str(4 * 1024**3)
        quota = int((cgroup / "cpu/cpu.cfs_quota_us").read_text())
        period = int((cgroup / "cpu/cpu.cfs_period_us").read_text())
    assert quota == 2 * period


def test_wait():
    time.sleep(120)


def test_allocate():
    blocks = []
    for _ in range(130):
        blocks.append(bytearray(b"x" * (32 * 1024**2)))
