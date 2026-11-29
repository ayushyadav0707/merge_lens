"""Create or verify a case wheel lock on an exact, already-local sandbox image."""

import argparse
import json
import re
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from mergelens.runner import SandboxError, SandboxRunner, SandboxStatus, _stage_repository

from scripts.case_wheels import LockError


def run_lock(runner, mode: str, wheelhouse: Path, source: Path, output: Path, image: str) -> Path:
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise LockError("Use an exact local image ID for dependency locking")
    if wheelhouse.is_symlink() or not wheelhouse.is_dir():
        raise LockError("Expected a local directory of wheels")
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    destination = output.resolve()
    for path in (source, wheelhouse):
        path = path.resolve()
        if destination.is_relative_to(path) or path.is_relative_to(destination):
            raise LockError("The output and dependency inputs must be disjoint")

    bundle_names = ("requirements.lock", "wheel-lock.json")
    if mode == "resolve":
        inputs = {"requests.txt": source}
        artifacts = bundle_names
    elif mode == "verify":
        inputs = {name: source / name for name in bundle_names}
        artifacts = ("verified-lock.json",)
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
        result = runner.run(
            ["python", "-m", "case_wheels", mode, image], repository, exports,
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="mode", required=True)
    for mode in ("resolve", "verify"):
        command = commands.add_parser(mode)
        command.add_argument("--image", required=True, help="Exact local sha256 image ID.")
        command.add_argument("--wheelhouse", required=True, type=Path, help="Local directory containing wheel files.")
        command.add_argument("--output", required=True, type=Path, help="Fresh directory for logs and artifacts.")
        option = "--requests" if mode == "resolve" else "--bundle"
        command.add_argument(option, required=True, type=Path, dest="source")
    args = parser.parse_args()
    try:
        print(run_lock(SandboxRunner(), args.mode, args.wheelhouse, args.source, args.output, args.image))
    except (OSError, LockError, SandboxError) as error:
        parser.exit(1, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
