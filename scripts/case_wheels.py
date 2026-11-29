"""Resolve, verify and build local wheels inside the target sandbox (Python 3.8+)."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from email.parser import BytesParser
from pathlib import Path
from urllib.parse import unquote, urlparse
from zipfile import BadZipFile, ZipFile


_PIN = re.compile(r"([a-zA-Z0-9](?:[a-zA-Z0-9._-]*[a-zA-Z0-9])?)\s*==\s*([vV]?[0-9][a-zA-Z0-9.!+_-]*)")
_WHEEL = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.!+-]*\.whl")
_SDIST = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.!+-]*\.(?:tar\.gz|zip)")
_SHA256 = re.compile(r"[0-9a-f]{64}")
_LOCK = "requirements.lock"
_RECEIPT = "wheel-lock.json"


class LockError(ValueError):
    """The provided dependency inputs could not produce or replay a lock."""


def _canonical_name(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def read_pins(contents):
    pins = {}
    for number, line in enumerate(contents.decode("utf-8").splitlines(), 1):
        text = line.partition("#")[0].strip()
        if not text:
            continue
        pin = _PIN.fullmatch(text)
        if pin is None:
            raise LockError(f"Expected a name==version pin on line {number}")
        name, version = _canonical_name(pin[1]), pin[2]
        if name in pins:
            raise LockError(f"Duplicate pin for {name} on line {number}")
        pins[name] = version
    if not pins:
        raise LockError("The dependency requests contain no pins")
    return pins


def _file_sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _wheel_path(wheelhouse, filename):
    if not isinstance(filename, str) or not _WHEEL.fullmatch(filename):
        raise LockError(f"Unsupported wheel filename: {filename!r}")
    path = wheelhouse / filename
    if path.is_symlink() or not path.is_file():
        raise LockError(f"Expected a regular local wheel: {filename}")
    return path


def render_lock(artifacts):
    pins = {}
    for item in artifacts:
        name, version, digest = item["name"], item["version"], item["sha256"]
        pin = _PIN.fullmatch(f"{name}=={version}")
        if not pin or pin.groups() != (name, version) or name != _canonical_name(name):
            raise LockError(f"Invalid resolved pin for {name!r}")
        if not isinstance(digest, str) or not _SHA256.fullmatch(digest):
            raise LockError(f"Invalid wheel hash for {name}")
        if name in pins:
            raise LockError(f"Resolution selected multiple wheels for {name}")
        pins[name] = f"{name}=={version} --hash=sha256:{digest}\n"
    if not pins:
        raise LockError("The resolution selected no wheels")
    return "".join(pins[name] for name in sorted(pins)).encode("ascii")


def make_lock(wheelhouse, report):
    if report["version"] != "1":
        raise LockError("Unsupported pip installation report version")
    wheelhouse = wheelhouse.resolve()
    artifacts = []
    for item in report["install"]:
        source = item["download_info"]
        url = urlparse(source["url"])
        path = Path(unquote(url.path))
        if url.scheme != "file" or url.netloc or url.query or url.fragment or path.parent != wheelhouse:
            raise LockError("pip selected an artifact outside the local wheelhouse")
        wheel = _wheel_path(wheelhouse, path.name)
        digest = _file_sha256(wheel)
        reported = source.get("archive_info", {}).get("hashes", {}).get("sha256")
        if reported is not None and reported != digest:
            raise LockError(f"pip reported a different SHA-256 for {wheel.name}")
        metadata = item["metadata"]
        artifacts.append({
            "name": _canonical_name(metadata["name"]),
            "version": metadata["version"],
            "filename": wheel.name,
            "sha256": digest,
        })
    return sorted(artifacts, key=lambda item: item["name"])


def _check_wheels(wheelhouse):
    from pip._vendor.packaging.requirements import Requirement
    from pip._vendor.packaging.utils import parse_wheel_filename

    for candidate in sorted(wheelhouse.iterdir()):
        wheel = _wheel_path(wheelhouse, candidate.name)
        parse_wheel_filename(wheel.name)
        with ZipFile(wheel) as archive:
            paths = [name for name in archive.namelist()
                     if name.count("/") == 1 and name.endswith(".dist-info/METADATA")]
            if len(paths) != 1:
                raise LockError(f"Expected one METADATA file in {wheel.name}")
            metadata = BytesParser().parsebytes(archive.read(paths[0]), headersonly=True)
        for value in metadata.get_all("Requires-Dist", []):
            if Requirement(value).url is not None:
                raise LockError(f"Direct URL requirement in {wheel.name}: {value}")


def _target(image):
    from pip import __version__
    from pip._vendor.packaging.markers import default_environment

    return {"image_id": image, "pip_version": __version__, "markers": default_environment()}


def _pip(*arguments, compiler=None):
    environment = {"PATH": os.defpath, "PIP_CONFIG_FILE": os.devnull, "HOME": "/scratch", "TMPDIR": "/scratch"}
    if compiler is not None:
        environment["CC"] = str(compiler)
    subprocess.run(
        [sys.executable, "-I", "-m", "pip", "--isolated", "--disable-pip-version-check", "--no-cache-dir",
         *arguments],
        env=environment, check=True,
    )


def _write_json(path, value):
    path.write_text(json.dumps(value, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def resolve(wheelhouse, scratch, image):
    from pip._vendor.packaging.version import Version

    requests = (scratch / "requests.txt").read_bytes()
    pins = read_pins(requests)
    for version in pins.values():
        Version(version)
    _check_wheels(wheelhouse)
    requirements = scratch / "pins.txt"
    requirements.write_text("".join(f"{name}=={pins[name]}\n" for name in sorted(pins)), encoding="ascii")
    report_path = scratch / "resolution.json"
    _pip(
        "install", "--dry-run", "--ignore-installed", "--no-index", "--only-binary=:all:",
        "--find-links", str(wheelhouse), "--report", str(report_path), "-r", str(requirements),
    )
    artifacts = make_lock(wheelhouse, json.loads(report_path.read_text(encoding="utf-8")))
    resolved = {row["name"]: row["version"] for row in artifacts}
    for name, version in pins.items():
        if name not in resolved or Version(resolved[name]) != Version(version):
            raise LockError(f"pip did not select the exact pin {name}=={version}")
    lock = render_lock(artifacts)
    (scratch / _LOCK).write_bytes(lock)
    _write_json(scratch / _RECEIPT, {
        "version": 1,
        "target": _target(image),
        "requests_sha256": hashlib.sha256(requests).hexdigest(),
        "lock_sha256": hashlib.sha256(lock).hexdigest(),
        "wheels": artifacts,
    })


def _install_locked_environment(wheelhouse, scratch, image):
    receipt = json.loads((scratch / _RECEIPT).read_text(encoding="utf-8"))
    lock = (scratch / _LOCK).read_bytes()
    target = _target(image)
    if receipt["version"] != 1 or receipt["target"] != target:
        raise LockError("The lock was resolved for a different target")
    if receipt["lock_sha256"] != hashlib.sha256(lock).hexdigest() or render_lock(receipt["wheels"]) != lock:
        raise LockError("Lock contents differ from the recorded wheel pins")
    _check_wheels(wheelhouse)
    selected = scratch / "selected-wheels"
    selected.mkdir()
    for item in receipt["wheels"]:
        wheel = _wheel_path(wheelhouse, item["filename"])
        if _file_sha256(wheel) != item["sha256"]:
            raise LockError(f"Wheel SHA-256 mismatch: {wheel.name}")
        (selected / wheel.name).symlink_to(wheel)

    # Replaying into the harness itself could allow already-installed packages to satisfy a pin.
    environment = scratch / "venv"
    subprocess.run([sys.executable, "-I", "-m", "venv", "--without-pip", str(environment)], check=True)
    _pip(
        "--python", str(environment), "install", "--no-index", "--only-binary=:all:",
        "--no-deps", "--require-hashes", "--find-links", str(selected), "-r", str(scratch / _LOCK),
    )
    _pip("--python", str(environment), "check")
    return environment, receipt


def verify(wheelhouse, scratch, image):
    _, receipt = _install_locked_environment(wheelhouse, scratch, image)
    _write_json(scratch / "verified-lock.json", {
        "target": receipt["target"], "lock_sha256": receipt["lock_sha256"], "wheel_count": len(receipt["wheels"]),
    })


def verify_toolchain(root, expected_sha256):
    """Check the complete read-only compiler tree before loading build tools."""
    manifest = root / "toolchain.json"
    if root.is_symlink() or manifest.is_symlink() or not manifest.is_file():
        raise LockError("Expected a regular native toolchain manifest")
    contents = manifest.read_bytes()
    if hashlib.sha256(contents).hexdigest() != expected_sha256:
        raise LockError("Native toolchain manifest SHA-256 differs from the pin")
    pin = json.loads(contents)
    if not isinstance(pin, dict) or pin.get("version") != 1:
        raise LockError("Invalid native toolchain manifest")
    files = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise LockError(f"Unexpected entry in the native toolchain: {path.relative_to(root)}")
        if path.is_file() and path != manifest:
            files[path.relative_to(root).as_posix()] = {
                "sha256": _file_sha256(path), "executable": bool(path.stat().st_mode & 0o111),
            }
    if files != pin.get("files"):
        raise LockError("Native toolchain files differ from the manifest")
    compiler = root / "bin/cc"
    if "bin/cc" not in files or not os.access(compiler, os.X_OK):
        raise LockError("Native toolchain requires an executable bin/cc")
    return compiler


def build(wheelhouse, scratch, image, filename, expected_sha256, toolchain_sha256=None):
    if not _SDIST.fullmatch(filename or "") or not _SHA256.fullmatch(expected_sha256 or ""):
        raise LockError("Provide a local source archive filename and its SHA-256")
    source = wheelhouse.parent / "source" / filename
    if source.is_symlink() or not source.is_file():
        raise LockError(f"Expected a regular source archive: {filename}")
    digest = _file_sha256(source)
    if digest != expected_sha256:
        raise LockError(f"Source SHA-256 mismatch: {filename}")

    compiler = None
    if toolchain_sha256 is not None:
        compiler = verify_toolchain(wheelhouse.parent / "toolchain", toolchain_sha256)
    environment, receipt = _install_locked_environment(wheelhouse, scratch, image)
    destination = scratch / "dist"
    destination.mkdir()
    _pip(
        "--python", str(environment), "wheel", "--no-index", "--no-deps",
        "--no-build-isolation", "--check-build-dependencies",
        "--wheel-dir", str(destination), str(source),
        compiler=compiler,
    )
    wheels = list(destination.iterdir())
    if len(wheels) != 1:
        raise LockError(f"Expected exactly one built wheel for {filename}")
    _check_wheels(destination)
    wheel = wheels[0]
    shutil.copyfile(wheel, scratch / "built-wheel.whl")
    _write_json(scratch / "source-build.json", {
        "target": receipt["target"],
        "source_filename": filename,
        "source_sha256": digest,
        "build_lock_sha256": receipt["lock_sha256"],
        "toolchain_sha256": toolchain_sha256,
        "filename": wheel.name,
        "wheel_sha256": _file_sha256(wheel),
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("resolve", "verify", "build"))
    parser.add_argument("image")
    parser.add_argument("source", nargs="?")
    parser.add_argument("sha256", nargs="?")
    parser.add_argument("toolchain_sha256", nargs="?")
    args = parser.parse_args()
    wheelhouse, scratch = Path("/repo/wheels"), Path("/scratch")
    try:
        if args.mode == "build":
            build(wheelhouse, scratch, args.image, args.source, args.sha256, args.toolchain_sha256)
        elif args.mode == "resolve":
            resolve(wheelhouse, scratch, args.image)
        else:
            verify(wheelhouse, scratch, args.image)
    except (BadZipFile, OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        print(f"Offline wheel lock {args.mode} failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
