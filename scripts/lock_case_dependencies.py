"""Lock case dependencies or build a source wheel on an already-local sandbox image."""

import argparse
import json
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from mergelens.runner import SandboxError, SandboxRunner, SandboxStatus, _stage_repository

from scripts.case_wheels import LockError, _file_sha256, _SDIST, _SHA256, _WHEEL


def _run_operation(
    runner, mode: str, wheelhouse: Path, source: Path, output: Path, image: str,
    *, build_input: tuple[Path, str] | None = None,
    toolchain_input: tuple[Path, str] | None = None,
) -> Path:
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise LockError("Use an exact local image ID for dependency locking")
    if wheelhouse.is_symlink() or not wheelhouse.is_dir():
        raise LockError("Expected a local directory of wheels")
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    destination = output.resolve()
    protected = (source, wheelhouse, build_input[0]) if build_input else (source, wheelhouse)
    if toolchain_input:
        protected = (*protected, toolchain_input[0])
    for path in protected:
        path = path.resolve()
        if destination.is_relative_to(path) or path.is_relative_to(destination):
            raise LockError("The output and dependency inputs must be disjoint")

    bundle_names = ("requirements.lock", "wheel-lock.json")
    if mode == "resolve":
        inputs = {"requests.txt": source}
        artifacts = bundle_names
    elif mode in ("verify", "build"):
        inputs = {name: source / name for name in bundle_names}
        artifacts = ("built-wheel.whl", "source-build.json") if mode == "build" else ("verified-lock.json",)
    else:
        raise LockError(f"Unknown dependency lock mode {mode!r}")
    if any(path.is_symlink() or not path.is_file() for path in inputs.values()):
        raise LockError("Expected regular dependency input files")

    destination.mkdir(parents=True)
    exports = destination / "artifacts"
    with TemporaryDirectory(dir=destination, prefix="staged-") as work:
        repository = Path(work)
        _stage_repository(wheelhouse, repository / "wheels")
        shutil.copyfile(Path(__file__).with_name("case_wheels.py"), repository / "case_wheels.py")
        command = ["python", "-m", "case_wheels", mode, image]
        if build_input:
            archive, digest = build_input
            (repository / "source").mkdir()
            shutil.copyfile(archive, repository / "source" / archive.name)
            command.extend((archive.name, digest))
        if toolchain_input:
            toolchain, digest = toolchain_input
            _stage_repository(toolchain, repository / "toolchain")
            command.append(digest)
        result = runner.run(
            command, repository, exports,
            artifacts=artifacts, inputs=inputs, image=image,
        )
    (destination / "execution.json").write_text(json.dumps({
        "image_id": image, "mode": mode, "status": result.status.value, "returncode": result.returncode,
        "stdout": result.stdout, "stderr": result.stderr,
    }, indent=2) + "\n", encoding="utf-8")
    if result.status is not SandboxStatus.COMPLETED or result.returncode:
        raise LockError(f"Offline lock {mode} failed. See {destination / 'execution.json'}")
    if not all((exports / name).is_file() for name in artifacts):
        raise LockError(f"Offline lock {mode} did not return all expected artifacts")
    return exports


def run_lock(runner, mode: str, wheelhouse: Path, source: Path, output: Path, image: str) -> Path:
    if mode not in ("resolve", "verify"):
        raise LockError(f"Unknown dependency lock mode {mode!r}")
    return _run_operation(runner, mode, wheelhouse, source, output, image)


def run_source_build(
    runner, wheelhouse: Path, bundle: Path, archive: Path, source_sha256: str, output: Path, image: str,
    *, toolchain: Path | None = None, toolchain_sha256: str | None = None,
) -> Path:
    if not _SHA256.fullmatch(source_sha256):
        raise LockError("Provide the expected source SHA-256")
    if not _SDIST.fullmatch(archive.name) or archive.is_symlink() or not archive.is_file():
        raise LockError("Expected a regular local .tar.gz or .zip source archive")
    if (toolchain is None) != (toolchain_sha256 is None):
        raise LockError("Supply both the toolchain directory and its manifest SHA-256")
    toolchain_input = None
    if toolchain is not None:
        if not _SHA256.fullmatch(toolchain_sha256 or ""):
            raise LockError("Provide the expected native toolchain manifest SHA-256")
        if toolchain.is_symlink() or not toolchain.is_dir():
            raise LockError("Expected a local native toolchain directory")
        toolchain_input = (toolchain, toolchain_sha256)
    exports = _run_operation(
        runner, "build", wheelhouse, bundle, output, image,
        build_input=(archive, source_sha256), toolchain_input=toolchain_input,
    )
    try:
        receipt = json.loads((exports / "source-build.json").read_text(encoding="utf-8"))
    except ValueError as error:
        raise LockError("Invalid source build receipt") from error
    if not isinstance(receipt, dict):
        raise LockError("Invalid source build receipt")
    filename = receipt.get("filename")
    if not isinstance(filename, str) or not _WHEEL.fullmatch(filename):
        raise LockError("Invalid built wheel filename")
    if receipt.get("source_sha256") != source_sha256:
        raise LockError("Build receipt source SHA-256 differs from the supplied pin")
    if receipt.get("toolchain_sha256") != toolchain_sha256:
        raise LockError("Build receipt toolchain SHA-256 differs from the supplied pin")
    exported = exports / "built-wheel.whl"
    if _file_sha256(exported) != receipt.get("wheel_sha256"):
        raise LockError("Exported wheel SHA-256 differs from the build receipt")
    wheel = exports / filename
    exported.rename(wheel)
    return wheel


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    for mode in ("resolve", "verify", "build"):
        command = commands.add_parser(mode)
        command.add_argument("--image", required=True, help="Exact local sha256 image ID.")
        command.add_argument("--wheelhouse", required=True, type=Path, help="Local wheels (build tools in build mode).")
        command.add_argument("--output", required=True, type=Path, help="Fresh directory for logs and artifacts.")
        option = "--requests" if mode == "resolve" else "--bundle"
        command.add_argument(option, required=True, type=Path, dest="source")
        if mode == "build":
            command.add_argument("--archive", required=True, type=Path, help="Local .tar.gz or .zip source archive.")
            command.add_argument("--source-sha256", required=True, help="Expected SHA-256 of the source archive.")
            command.add_argument("--toolchain", type=Path, help="Optional local native compiler tree.")
            command.add_argument("--toolchain-sha256", help="Expected SHA-256 of its toolchain.json manifest.")
    args = parser.parse_args()
    try:
        runner = SandboxRunner()
        if args.mode == "build":
            result = run_source_build(
                runner, args.wheelhouse, args.source, args.archive, args.source_sha256, args.output, args.image,
                toolchain=args.toolchain, toolchain_sha256=args.toolchain_sha256,
            )
        else:
            result = run_lock(runner, args.mode, args.wheelhouse, args.source, args.output, args.image)
        print(result)
    except (OSError, LockError, SandboxError) as error:
        parser.exit(1, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
