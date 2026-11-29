import base64
import hashlib
import json
import shutil
import subprocess
import tarfile
from io import BytesIO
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


def test_source_build_preserves_wheel_filename_and_provenance(tmp_path):
    from scripts.lock_case_dependencies import run_source_build

    image = "sha256:" + "b" * 64
    source = tmp_path / "fixture-1.0.tar.gz"
    source.write_bytes(b"generated source")
    wheels = tmp_path / "tools"
    wheels.mkdir()
    bundle = tmp_path / "tool-lock"
    bundle.mkdir()
    for name in ("requirements.lock", "wheel-lock.json"):
        (bundle / name).write_text("fixture")
    output = tmp_path / "build"
    filename = "fixture-1.0-py3-none-any.whl"
    contents = b"generated wheel"

    class Runner:
        def run(self, command, repository, destination, **kwargs):
            assert command == ["python", "-m", "case_wheels", "build", image, source.name, sha(source.read_bytes())]
            assert (repository / "source" / source.name).read_bytes() == source.read_bytes()
            assert kwargs["artifacts"] == ("built-wheel.whl", "source-build.json")
            destination.mkdir()
            (destination / "built-wheel.whl").write_bytes(contents)
            (destination / "source-build.json").write_text(json.dumps({
                "filename": filename, "wheel_sha256": sha(contents), "source_sha256": sha(source.read_bytes()),
            }))
            return SandboxResult(SandboxStatus.COMPLETED, 0, "", "")

    wheel = run_source_build(Runner(), wheels, bundle, source, sha(source.read_bytes()), output, image)

    assert wheel == output / "artifacts" / filename
    assert wheel.read_bytes() == contents
    assert not (wheel.parent / "built-wheel.whl").exists()
    with pytest.raises(ValueError, match="SHA-256"):
        run_source_build(Runner(), wheels, bundle, source, "not-a-hash", tmp_path / "bad", image)


@pytest.mark.parametrize("filename,digest_ok", [("../escaped.whl", True), ("fixture-1.0-py3-none-any.whl", False)])
def test_source_build_rejects_inconsistent_output_receipt(tmp_path, filename, digest_ok):
    from scripts.lock_case_dependencies import run_source_build

    source = tmp_path / "fixture-1.0.zip"
    source.write_bytes(b"source")
    tools = tmp_path / "tools"
    tools.mkdir()
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    for name in ("requirements.lock", "wheel-lock.json"):
        (bundle / name).touch()

    class Runner:
        def run(self, command, repository, destination, **kwargs):
            destination.mkdir()
            (destination / "built-wheel.whl").write_bytes(b"wheel")
            (destination / "source-build.json").write_text(json.dumps({
                "filename": filename, "wheel_sha256": sha(b"wheel") if digest_ok else "0" * 64,
                "source_sha256": sha(b"source"),
            }))
            return SandboxResult(SandboxStatus.COMPLETED, 0, "", "")

    with pytest.raises(ValueError, match="wheel filename|wheel SHA-256"):
        run_source_build(Runner(), tools, bundle, source, sha(b"source"), tmp_path / "output", "sha256:" + "b" * 64)
    assert not (tmp_path / "output/escaped.whl").exists()


def test_source_archive_hash_is_checked_before_loading_build_tools(tmp_path, monkeypatch):
    from scripts import case_wheels

    source = tmp_path / "source"
    source.mkdir()
    (source / "fixture-1.0.zip").write_bytes(b"changed after approval")
    monkeypatch.setattr(
        case_wheels, "_install_locked_environment",
        lambda *args: pytest.fail("Build tools loaded before checking the source archive"),
    )
    with pytest.raises(case_wheels.LockError, match="Source SHA-256 mismatch"):
        case_wheels.build(tmp_path / "wheels", tmp_path, "image", "fixture-1.0.zip", "0" * 64)


@pytest.mark.parametrize("change", [None, "manifest", "bytes", "extra", "permissions", "symlink"])
def test_native_toolchain_pin_covers_all_compiler_files(tmp_path, change):
    from scripts.case_wheels import LockError, verify_toolchain

    toolchain = tmp_path / "toolchain"
    compiler = toolchain / "bin/cc"
    compiler.parent.mkdir(parents=True)
    compiler.write_text("generated compiler fixture\n")
    compiler.chmod(0o755)
    manifest = toolchain / "toolchain.json"
    manifest.write_text(json.dumps({
        "version": 1,
        "files": {"bin/cc": {"sha256": sha(compiler.read_bytes()), "executable": True}},
    }))
    digest = sha(manifest.read_bytes())
    if change is None:
        assert verify_toolchain(toolchain, digest) == compiler
        return
    if change == "manifest":
        manifest.write_text(manifest.read_text() + "\n")
    elif change == "bytes":
        compiler.write_text("wrong compiler\n")
    elif change == "extra":
        (toolchain / "unlisted").touch()
    elif change == "permissions":
        compiler.chmod(0o644)
    else:
        other = tmp_path / "other"
        other.write_bytes(compiler.read_bytes())
        compiler.unlink()
        compiler.symlink_to(other)
    with pytest.raises(LockError, match="toolchain|Toolchain"):
        verify_toolchain(toolchain, digest)


def generated_wheel(directory, name, version, requirements=(), module_contents=None):
    module = name.replace("-", "_")
    stem = f"{module}-{version}"
    info = f"{stem}.dist-info"
    files = {
        f"{module}.py": module_contents if module_contents is not None else f"VERSION = {version!r}\n".encode(),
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


BUILD_BACKEND = b'''
import base64
import hashlib
import os
import subprocess
import sysconfig
from pathlib import Path
from zipfile import ZipFile, ZipInfo


def build_wheel(wheel_directory, config_settings=None, metadata_directory=None):
    stem = "source_fixture-1.0"
    info = stem + ".dist-info"
    source = Path("source_fixture.c")
    tag, purelib = "py3-none-any", "true"
    if source.is_file():
        module = Path("source_fixture" + sysconfig.get_config_var("EXT_SUFFIX"))
        subprocess.run([os.environ["CC"], "-shared", "-fPIC", str(source), "-o", str(module)], check=True)
        tag, purelib = "cp38-cp38-linux_x86_64", "false"
    else:
        module = Path("source_fixture.py")
    files = {
        module.name: module.read_bytes(),
        info + "/METADATA": b"Metadata-Version: 2.1\\nName: source-fixture\\nVersion: 1.0\\n\\n",
        info + "/WHEEL": f"Wheel-Version: 1.0\\nRoot-Is-Purelib: {purelib}\\nTag: {tag}\\n\\n".encode(),
    }
    record = []
    for path, content in files.items():
        value = base64.urlsafe_b64encode(hashlib.sha256(content).digest()).rstrip(b"=").decode("ascii")
        record.append(f"{path},sha256={value},{len(content)}")
    record.append(info + "/RECORD,,")
    files[info + "/RECORD"] = ("\\n".join(record) + "\\n").encode()
    filename = stem + "-" + tag + ".whl"
    with ZipFile(Path(wheel_directory) / filename, "w") as archive:
        for path, content in files.items():
            archive.writestr(ZipInfo(path), content)
    return filename
'''


NATIVE_SOURCE = b"""
#define PY_SSIZE_T_CLEAN
#include <Python.h>

static PyObject *answer(PyObject *self, PyObject *unused) {
    return PyLong_FromLong(42);
}

static PyMethodDef methods[] = {
    {"answer", answer, METH_NOARGS, "Return the fixture result."},
    {NULL, NULL, 0, NULL}
};
static struct PyModuleDef module = {PyModuleDef_HEAD_INIT, "source_fixture", NULL, -1, methods};
PyMODINIT_FUNC PyInit_source_fixture(void) {
    return PyModule_Create(&module);
}
"""


def generated_sdist(directory, backend_version, *, native=False):
    directory.mkdir()
    source = directory / "source-fixture-1.0.tar.gz"
    with tarfile.open(source, "w:gz") as archive:
        files = {
            "pyproject.toml": (
                f'[build-system]\nrequires = ["fixture-backend=={backend_version}"]\n'
                'build-backend = "fixture_backend"\n'
            ).encode(),
            "source_fixture.py": b"RESULT = 42\n",
        }
        if native:
            files["source_fixture.c"] = NATIVE_SOURCE
        for path, content in files.items():
            info = tarfile.TarInfo("source-fixture-1.0/" + path)
            info.size = len(content)
            archive.addfile(info, BytesIO(content))
    return source


FIXTURE_COMPILER = """#!/usr/local/bin/python
import subprocess
import sys
import sysconfig
from pathlib import Path

root = Path(__file__).resolve().parents[1]
shared, pic, source, output_flag, output = sys.argv[1:]
assert (shared, pic, output_flag) == ("-shared", "-fPIC", "-o")
assembly = Path("/scratch/fixture.s")
obj = Path("/scratch/fixture.o")

def tool(name, *args):
    subprocess.run(
        [str(root / "lib/ld-linux-x86-64.so.2"), "--inhibit-cache", "--library-path",
         str(root / "lib"), str(root / "bin" / name), *map(str, args)],
        check=True,
    )

tool("cc1", "-quiet", "-fPIC", "-O2", "-fno-stack-protector", "-fno-builtin", "-nostdinc",
     "-I", sysconfig.get_path("include"), "-isystem", root / "gcc-headers",
     "-isystem", root / "headers/x86_64-linux-gnu", "-isystem", root / "headers",
     source, "-o", assembly)
tool("as", "--64", "-o", obj, assembly)
tool("ld", "-shared", "--hash-style=both", "-o", output, obj)
"""


def pin_local_fixture_toolchain(directory):
    """Copy the installed WSL compiler and pin each file without downloading packages."""
    def read(*command):
        return subprocess.check_output(command, text=True, timeout=30).strip()

    gcc = "/usr/bin/gcc"
    (directory / "bin").mkdir(parents=True)
    (directory / "lib").mkdir()
    for name in ("cc1", "as", "ld"):
        executable = read(gcc, "-print-prog-name=" + name)
        installed = Path(shutil.which(executable) or executable).resolve(strict=True)
        shutil.copy2(installed, directory / "bin" / name)
        for line in read("/usr/bin/ldd", str(installed)).splitlines():
            fields = line.split()
            library = fields[2] if len(fields) > 2 and fields[1] == "=>" else fields[0]
            if library.startswith("/"):
                path = Path(library)
                shutil.copy2(path, directory / "lib" / path.name)

    packages = ("libc6-dev", "linux-libc-dev", "libcrypt-dev")
    include = Path("/usr/include")
    for package in packages:
        for line in read("/usr/bin/dpkg-query", "-L", package).splitlines():
            path = Path(line)
            if path.is_relative_to(include) and path.is_file():
                staged = directory / "headers" / path.relative_to(include)
                staged.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, staged)
    shutil.copytree(read(gcc, "-print-file-name=include"), directory / "gcc-headers")
    compiler = directory / "bin/cc"
    compiler.write_text(FIXTURE_COMPILER, encoding="ascii")
    compiler.chmod(0o755)
    files = {
        path.relative_to(directory).as_posix(): {
            "sha256": sha(path.read_bytes()), "executable": bool(path.stat().st_mode & 0o111),
        } for path in sorted(directory.rglob("*")) if path.is_file()
    }
    pin = {
        "version": 1, "files": files,
        "gcc": read(gcc, "--version").splitlines()[0],
        "binutils": read("/usr/bin/ld", "--version").splitlines()[0],
        "headers": read("/usr/bin/dpkg-query", "-W", *packages).splitlines(),
    }
    manifest = directory / "toolchain.json"
    manifest.write_text(json.dumps(pin, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return sha(manifest.read_bytes())


@pytest.mark.native_wheel
def test_live_native_wheel_on_python383(tmp_path):
    from scripts.lock_case_dependencies import run_lock, run_source_build

    harness = Path(__file__).resolve().parents[1] / "docs/environment-locks/python-3.8.3-legacy-harness.json"
    image = json.loads(harness.read_text())["image_id"]
    runner = SandboxRunner()
    toolchain = tmp_path / "toolchain"
    toolchain_sha256 = pin_local_fixture_toolchain(toolchain)
    tools = tmp_path / "tools"
    tools.mkdir()
    generated_wheel(tools, "fixture-backend", "1.0", module_contents=BUILD_BACKEND)
    pins = tmp_path / "tools.txt"
    pins.write_text("fixture-backend==1.0\n")
    bundle = run_lock(runner, "resolve", tools, pins, tmp_path / "tools-lock", image)
    source = generated_sdist(tmp_path / "source", "1.0", native=True)
    wheel = run_source_build(
        runner, tools, bundle, source, sha(source.read_bytes()), tmp_path / "built", image,
        toolchain=toolchain, toolchain_sha256=toolchain_sha256,
    )
    assert wheel.name == "source_fixture-1.0-cp38-cp38-linux_x86_64.whl"
    receipt = json.loads((wheel.parent / "source-build.json").read_text())
    assert receipt["toolchain_sha256"] == toolchain_sha256 and receipt["wheel_sha256"] == sha(wheel.read_bytes())
    assert receipt["target"]["markers"]["python_full_version"] == "3.8.3"

    runtime = tmp_path / "runtime-wheels"
    runtime.mkdir()
    shutil.copyfile(wheel, runtime / wheel.name)
    requests = tmp_path / "runtime.txt"
    requests.write_text("source-fixture==1.0\n")
    lock = run_lock(runner, "resolve", runtime, requests, tmp_path / "runtime-lock", image)
    run_lock(runner, "verify", runtime, lock, tmp_path / "runtime-verified", image)

    # Native ELF loading requires an executable mount. Keep the scratch mount noexec.
    fixture = tmp_path / "import-fixture"
    fixture.mkdir()
    name = "source_fixture.cpython-38-x86_64-linux-gnu.so"
    with ZipFile(wheel) as archive:
        (fixture / name).write_bytes(archive.read(name))
    dynamic = subprocess.check_output(["/usr/bin/readelf", "-d", str(fixture / name)], text=True, timeout=10)
    (tmp_path / "elf-dynamic.txt").write_text(dynamic)
    assert "(NEEDED)" not in dynamic
    (fixture / "probe.py").write_text(
        "import source_fixture, sys\n"
        "assert sys.version_info[:3] == (3, 8, 3)\n"
        "assert source_fixture.answer() == 42\n"
        "print('CPython 3.8.3 native answer:', source_fixture.answer())\n"
    )
    result = runner.run(["python", "-m", "probe"], fixture, tmp_path / "import", image=image)
    assert result.status is SandboxStatus.COMPLETED and result.returncode == 0, result.stderr
    (tmp_path / "import-result.txt").write_text(result.stdout)
    assert result.stdout == "CPython 3.8.3 native answer: 42\n"
    assert not runner.list_containers()


@pytest.mark.legacy_lock
def test_live_offline_source_build_with_locked_backend(tmp_path):
    from scripts.case_wheels import LockError
    from scripts.lock_case_dependencies import run_lock, run_source_build

    harness = Path(__file__).resolve().parents[1] / "docs/environment-locks/python-3.8.3-legacy-harness.json"
    image = json.loads(harness.read_text())["image_id"]
    runner = SandboxRunner()
    tools = tmp_path / "tools"
    tools.mkdir()
    generated_wheel(tools, "fixture-backend", "1.0", module_contents=BUILD_BACKEND)
    pins = tmp_path / "tools.txt"
    pins.write_text("fixture-backend==1.0\n")
    bundle = run_lock(runner, "resolve", tools, pins, tmp_path / "tools-lock", image)
    source = generated_sdist(tmp_path / "source", "1.0")
    source_digest = sha(source.read_bytes())
    wheel = run_source_build(runner, tools, bundle, source, source_digest, tmp_path / "built", image)
    receipt = json.loads((wheel.parent / "source-build.json").read_text())
    assert receipt["source_sha256"] == source_digest
    assert receipt["build_lock_sha256"] == sha((bundle / "requirements.lock").read_bytes())
    assert receipt["wheel_sha256"] == sha(wheel.read_bytes())
    assert receipt["target"]["markers"]["python_full_version"] == "3.8.3"
    with ZipFile(wheel) as archive:
        assert archive.read("source_fixture.py") == b"RESULT = 42\n"

    runtime_wheels = tmp_path / "runtime-wheels"
    runtime_wheels.mkdir()
    shutil.copyfile(wheel, runtime_wheels / wheel.name)
    runtime_pins = tmp_path / "runtime.txt"
    runtime_pins.write_text("source-fixture==1.0\n")
    runtime_lock = run_lock(runner, "resolve", runtime_wheels, runtime_pins, tmp_path / "runtime-lock", image)
    proof = run_lock(runner, "verify", runtime_wheels, runtime_lock, tmp_path / "runtime-verified", image)
    assert json.loads((proof / "verified-lock.json").read_text())["wheel_count"] == 1

    with pytest.raises(LockError):
        run_source_build(runner, tools, bundle, source, "0" * 64, tmp_path / "wrong-source", image)
    assert "Source SHA-256 mismatch" in (tmp_path / "wrong-source/execution.json").read_text()
    assert not list((tmp_path / "wrong-source/artifacts").iterdir())

    other = generated_sdist(tmp_path / "missing-backend", "2.0")
    with pytest.raises(LockError):
        run_source_build(runner, tools, bundle, other, sha(other.read_bytes()), tmp_path / "wrong-tools", image)
    assert "fixture-backend==2.0" in (tmp_path / "wrong-tools/execution.json").read_text()
    assert not list((tmp_path / "wrong-tools/artifacts").iterdir())
    assert not runner.list_containers()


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
