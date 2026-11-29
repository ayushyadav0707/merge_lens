import hashlib
import json

import pytest

from mergelens.runner import SandboxResult, SandboxStatus


def sha(contents):
    return hashlib.sha256(contents).hexdigest()


@pytest.mark.parametrize("contents", [
    b"demo>=1\n", b"demo==1.*\n", b"demo @ https://example.invalid/demo.whl\n",
    b"-r other.txt\n", b"--extra-index-url https://example.invalid\n",
    b"demo==1\nDEMO==2\n", b"demo[extra]==1\n", b"demo==1; python_version < '3.9'\n",
])
def test_resolver_rejects_inputs_other_than_unique_exact_pins(contents):
    from scripts.case_wheels import LockError, read_pins

    with pytest.raises(LockError):
        read_pins(contents)


def test_local_resolution_becomes_a_deterministic_hashed_lock(tmp_path):
    from scripts.case_wheels import make_lock, read_pins, render_lock

    assert read_pins(b"# root pins\nDemo_Package == 2.1 # exact\n") == {"demo-package": "2.1"}
    files = [tmp_path / "zeta-1.0-py3-none-any.whl", tmp_path / "alpha-2.1-py3-none-any.whl"]
    for file in files:
        file.write_bytes(file.name.encode())
    report = {
        "version": "1",
        "install": [
            {"metadata": {"name": "Zeta", "version": "1.0"}, "download_info": {"url": files[0].as_uri()}},
            {"metadata": {"name": "alpha", "version": "2.1"}, "download_info": {"url": files[1].as_uri()}},
        ],
    }
    artifacts = make_lock(tmp_path, report)
    assert [item["filename"] for item in artifacts] == [files[1].name, files[0].name]
    assert render_lock(artifacts).decode().splitlines() == [
        f"alpha==2.1 --hash=sha256:{sha(files[1].read_bytes())}",
        f"zeta==1.0 --hash=sha256:{sha(files[0].read_bytes())}",
    ]
    report["install"].reverse()
    assert make_lock(tmp_path, report) == artifacts


@pytest.mark.parametrize("invalid", ["remote", "outside", "hash", "symlink"])
def test_resolver_report_must_reference_intact_local_wheels(tmp_path, invalid):
    from scripts.case_wheels import LockError, make_lock

    wheelhouse = tmp_path / "wheels"
    wheelhouse.mkdir()
    path = wheelhouse / "demo-1.0-py3-none-any.whl"
    outside = tmp_path / path.name
    outside.write_bytes(b"outside")
    if invalid == "symlink":
        path.symlink_to(outside)
    else:
        path.write_bytes(b"selected")
    url = path.as_uri()
    if invalid == "remote":
        url = "https://example.invalid/" + path.name
    if invalid == "outside":
        url = outside.as_uri()
    report = {"version": "1", "install": [{
        "metadata": {"name": "demo", "version": "1.0"},
        "download_info": {
            "url": url,
            "archive_info": {"hashes": {"sha256": "0" * 64}} if invalid == "hash" else {},
        },
    }]}
    with pytest.raises(LockError):
        make_lock(wheelhouse, report)


def test_wrapper_uses_a_private_wheelhouse_and_an_exact_image(tmp_path):
    from scripts.lock_case_dependencies import run_lock

    image = "sha256:" + "b" * 64
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    (wheels / "demo-1.0-py3-none-any.whl").write_bytes(b"fixture")
    pins = tmp_path / "requests.txt"
    pins.write_text("demo==1.0\n")
    output = tmp_path / "result"

    class Runner:
        def run(self, command, repository, destination, **kwargs):
            assert command == ["python", "-m", "case_wheels", "resolve", image]
            assert repository != wheels and (repository / "case_wheels.py").is_file()
            assert (repository / "wheels" / "demo-1.0-py3-none-any.whl").read_bytes() == b"fixture"
            assert kwargs["image"] == image and kwargs["inputs"] == {"requests.txt": pins}
            assert kwargs["artifacts"] == ("requirements.lock", "wheel-lock.json")
            destination.mkdir()
            (destination / "requirements.lock").write_text("fixture\n")
            (destination / "wheel-lock.json").write_text("{}\n")
            return SandboxResult(SandboxStatus.COMPLETED, 0, "", "")

    exports = run_lock(Runner(), "resolve", wheels, pins, output, image)

    assert exports == output / "artifacts"
    assert json.loads((output / "execution.json").read_text())["returncode"] == 0
    assert not list(output.glob("staged-*"))
    with pytest.raises(FileExistsError):
        run_lock(Runner(), "resolve", wheels, pins, output, image)
    with pytest.raises(ValueError, match="exact local image"):
        run_lock(Runner(), "resolve", wheels, pins, tmp_path / "bad", "mergelens:latest")
    with pytest.raises(ValueError, match="disjoint"):
        run_lock(Runner(), "resolve", wheels, pins, wheels / "nested", image)
