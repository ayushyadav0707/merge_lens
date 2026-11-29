import base64
import hashlib
import json
import shutil
from pathlib import Path
from zipfile import ZipFile, ZipInfo

import pytest

from mergelens.runner import SandboxResult, SandboxRunner, SandboxStatus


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


def generated_wheel(directory, name, version, requirements=()):
    module = name.replace("-", "_")
    stem = f"{module}-{version}"
    info = f"{stem}.dist-info"
    files = {
        f"{module}.py": f"VERSION = {version!r}\n".encode(),
        f"{info}/METADATA": (
            f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n"
            + "".join(f"Requires-Dist: {item}\n" for item in requirements) + "\n"
        ).encode(),
        f"{info}/WHEEL": b"Wheel-Version: 1.0\nRoot-Is-Purelib: true\nTag: py3-none-any\n\n",
    }
    record = []
    for path, contents in files.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(contents).digest()).rstrip(b"=").decode("ascii")
        record.append(f"{path},sha256={digest},{len(contents)}")
    record.append(f"{info}/RECORD,,")
    files[f"{info}/RECORD"] = ("\n".join(record) + "\n").encode()
    wheel = directory / f"{stem}-py3-none-any.whl"
    with ZipFile(wheel, "w") as archive:
        for path, contents in files.items():
            archive.writestr(ZipInfo(path), contents)
    return wheel


@pytest.mark.legacy_lock
def test_live_offline_wheel_lock_on_pinned_python(tmp_path):
    from scripts.case_wheels import LockError
    from scripts.lock_case_dependencies import run_lock

    harness = Path(__file__).resolve().parents[1] / "docs/environment-locks/python-3.8.3-legacy-harness.json"
    image = json.loads(harness.read_text())["image_id"]
    runner = SandboxRunner()
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    generated_wheel(wheels, "lock-fixture-root", "1.0", (
        'lock-fixture-leaf==2.0; python_version < "3.9"',
        'lock-fixture-absent; python_version >= "3.9"',
    ))
    generated_wheel(wheels, "lock-fixture-leaf", "1.0")
    chosen = generated_wheel(wheels, "lock-fixture-leaf", "2.0")
    requests = tmp_path / "requests.txt"
    requests.write_text("lock-fixture-root==1.0\n")

    bundle = run_lock(runner, "resolve", wheels, requests, tmp_path / "resolved", image)
    repeat = run_lock(runner, "resolve", wheels, requests, tmp_path / "repeated", image)
    for artifact in ("requirements.lock", "wheel-lock.json"):
        assert (bundle / artifact).read_bytes() == (repeat / artifact).read_bytes()
    receipt = json.loads((bundle / "wheel-lock.json").read_text())
    assert receipt["target"]["markers"]["python_full_version"] == "3.8.3"
    assert receipt["target"]["markers"]["platform_machine"] == "x86_64"
    assert receipt["target"]["pip_version"] == "25.0.1"
    assert receipt["requests_sha256"] == sha(requests.read_bytes())
    assert [(row["name"], row["version"]) for row in receipt["wheels"]] == [
        ("lock-fixture-leaf", "2.0"), ("lock-fixture-root", "1.0"),
    ]
    assert receipt["wheels"][0]["sha256"] == sha(chosen.read_bytes())

    verified = run_lock(runner, "verify", wheels, bundle, tmp_path / "verified", image)
    proof = json.loads((verified / "verified-lock.json").read_text())
    assert proof == {"lock_sha256": sha((bundle / "requirements.lock").read_bytes()),
                     "target": receipt["target"], "wheel_count": 2}
    assert "No broken requirements found" in (verified.parent / "execution.json").read_text()

    conflicting = tmp_path / "conflict.txt"
    conflicting.write_text("lock-fixture-root==1.0\nlock-fixture-leaf==1.0\n")
    with pytest.raises(LockError):
        run_lock(runner, "resolve", wheels, conflicting, tmp_path / "conflict", image)
    assert "ResolutionImpossible" in (tmp_path / "conflict/execution.json").read_text()
    assert not list((tmp_path / "conflict/artifacts").iterdir())

    missing = tmp_path / "missing-wheels"
    shutil.copytree(wheels, missing, ignore=shutil.ignore_patterns(chosen.name))
    with pytest.raises(LockError):
        run_lock(runner, "resolve", missing, requests, tmp_path / "missing", image)
    assert "No matching distribution found" in (tmp_path / "missing/execution.json").read_text()
    assert not list((tmp_path / "missing/artifacts").iterdir())

    other = tmp_path / "altered-wheels"
    shutil.copytree(wheels, other)
    with (other / chosen.name).open("ab") as stream:
        stream.write(b"changed")
    with pytest.raises(LockError):
        run_lock(runner, "verify", other, bundle, tmp_path / "altered", image)
    assert "Wheel SHA-256 mismatch" in (tmp_path / "altered/execution.json").read_text()
    assert not list((tmp_path / "altered/artifacts").iterdir())

    url_wheels = tmp_path / "url-wheels"
    url_wheels.mkdir()
    generated_wheel(url_wheels, "lock-fixture-root", "1.0", (
        "lock-fixture-leaf @ https://example.invalid/package.whl",
    ))
    with pytest.raises(LockError):
        run_lock(runner, "resolve", url_wheels, requests, tmp_path / "direct-url", image)
    assert "Direct URL requirement" in (tmp_path / "direct-url/execution.json").read_text()
    assert not list((tmp_path / "direct-url/artifacts").iterdir())
    assert not runner.list_containers()
