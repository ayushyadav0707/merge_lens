"""Assemble a local runtime image from a replayed wheel lock and local OCI base."""

import argparse
import hashlib
import json
import re
import shutil
import tarfile
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory

from mergelens.runner import SandboxError, SandboxRunner
from scripts.case_wheels import LockError, _file_sha256, _wheel_path, render_lock


_IMAGE_ID = re.compile(r"sha256:[0-9a-f]{64}")
_BLOB = re.compile(r"blobs/sha256/([0-9a-f]{64})")
_RECIPE = Path(__file__).with_name("case-runtime.Dockerfile")
_PLUGIN = Path(__file__).resolve().parents[1] / "mergelens" / "runner" / "mergelens_pytest.py"


class AssemblyError(ValueError):
    """The supplied local image or wheel artifacts cannot be assembled."""


def extract_oci_image(archive_path: Path, layout: Path, image: str) -> None:
    """Copy only OCI files and check that the export identifies the requested image."""
    layout.mkdir()
    with tarfile.open(archive_path, "r:*") as archive:
        for member in archive:
            name = member.name
            if name in ("manifest.json", "repositories"):
                continue
            if member.isdir() and name.rstrip("/") in ("blobs", "blobs/sha256"):
                continue
            blob = _BLOB.fullmatch(name)
            if not member.isfile() or (name not in ("index.json", "oci-layout") and not blob):
                raise AssemblyError(f"Unexpected local OCI archive entry: {name}")
            target = layout / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(member) as source, target.open("xb") as output:
                shutil.copyfileobj(source, output)
            if blob and _file_sha256(target) != blob[1]:
                raise AssemblyError(f"Local OCI blob does not match its digest: {name}")
    if not (layout / "index.json").is_file() or not (layout / "oci-layout").is_file():
        raise AssemblyError("The local Docker export did not include an OCI layout")
    index = json.loads((layout / "index.json").read_bytes())
    contents = json.loads((layout / "oci-layout").read_bytes())
    if (
        not isinstance(contents, dict) or contents.get("imageLayoutVersion") != "1.0.0"
        or not isinstance(index, dict) or index.get("schemaVersion") != 2
    ):
        raise AssemblyError("Unsupported local OCI layout")
    descriptors = index.get("manifests", [])
    if (
        not _IMAGE_ID.fullmatch(image)
        or not isinstance(descriptors, list) or not all(isinstance(entry, dict) for entry in descriptors)
        or [entry.get("digest") for entry in descriptors] != [image]
        or not (layout / "blobs" / "sha256" / image[7:]).is_file()
    ):
        raise AssemblyError("Local OCI export differs from the requested image ID")


def _read(path: Path) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise AssemblyError(f"Expected a regular lock or receipt file: {path}")
    return path.read_bytes()


def stage_runtime(context: Path, wheels: Path, bundle: Path, replay: Path, image: str) -> dict:
    """Stage exactly the hashes from the verified closure."""
    lock = _read(bundle / "requirements.lock")
    receipt_bytes = _read(bundle / "wheel-lock.json")
    replay_bytes = _read(replay)
    try:
        receipt = json.loads(receipt_bytes)
        target = receipt["target"]
        artifacts = receipt["wheels"]
        digest = hashlib.sha256(lock).hexdigest()
        if receipt["version"] != 1 or target["image_id"] != image:
            raise AssemblyError("The wheel lock belongs to a different base image")
        if receipt["lock_sha256"] != digest or render_lock(artifacts) != lock:
            raise AssemblyError("Runtime requirements differ from the wheel lock")
        expected = {"target": target, "lock_sha256": digest, "wheel_count": len(artifacts)}
        if json.loads(replay_bytes) != expected:
            raise AssemblyError("The replay receipt does not verify this runtime lock")
    except (KeyError, TypeError, LockError, json.JSONDecodeError) as error:
        raise AssemblyError(f"Invalid wheel lock or replay receipt: {error}") from error

    selected = context / "wheels"
    selected.mkdir(parents=True)
    for artifact in artifacts:
        try:
            wheel = _wheel_path(wheels, artifact["filename"])
        except (KeyError, LockError) as error:
            raise AssemblyError(f"Invalid runtime wheel: {error}") from error
        staged = selected / wheel.name
        with wheel.open("rb") as source, staged.open("xb") as output:
            shutil.copyfileobj(source, output)
        if _file_sha256(staged) != artifact["sha256"]:
            raise AssemblyError(f"Runtime wheel SHA-256 differs from the lock: {wheel.name}")
    (context / "requirements.lock").write_bytes(lock)
    return {
        **expected,
        "wheel_lock_sha256": hashlib.sha256(receipt_bytes).hexdigest(),
        "replay_sha256": hashlib.sha256(replay_bytes).hexdigest(),
    }


def assemble_case_image(
    runner: SandboxRunner, *, image: str, wheels: Path, bundle: Path, replay: Path, output: Path,
) -> Path:
    if not _IMAGE_ID.fullmatch(image):
        raise AssemblyError("Provide a full, already-local base image ID")
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    output = output.resolve()
    for source in (wheels, bundle, replay):
        source = source.resolve()
        if output.is_relative_to(source) or source.is_relative_to(output):
            raise AssemblyError("Runtime image output and dependency inputs must be disjoint")
    output.mkdir(parents=True)
    with TemporaryDirectory(dir=output, prefix="assembly-") as directory:
        work = Path(directory)
        context = work / "context"
        provenance = stage_runtime(context, wheels, bundle, replay, image)
        recipe = shutil.copyfile(_RECIPE, context / "Dockerfile")
        plugin = shutil.copyfile(_PLUGIN, context / "mergelens_pytest.py")
        shutil.copyfile(recipe, output / "Dockerfile")
        archive = work / "base.tar"
        saved = runner._docker("image", "save", "--output", str(archive), image, timeout=300)
        if saved.returncode:
            raise AssemblyError(f"Could not export the local base image: {saved.stderr.strip()}")
        layout = work / "base"
        extract_oci_image(archive, layout, image)

        tag = "mergelens-runtime:" + uuid.uuid4().hex
        built = runner._docker(
            "buildx", "build", "--builder", "default", "--load", "--pull=false", "--network", "none",
            "--platform", "linux/amd64", "--build-context", f"pinned_base=oci-layout://{layout}@{image}",
            "--progress", "plain", "--tag", tag, str(context), timeout=15 * 60,
        )
        (output / "build.log").write_text(built.stdout + built.stderr, encoding="utf-8")
        if built.returncode:
            raise AssemblyError(f"Offline runtime image build failed. See {output / 'build.log'}")
        inspected = runner._docker("image", "inspect", "--format", "{{.Id}}", tag)
        image_id = inspected.stdout.strip()
        if inspected.returncode or not _IMAGE_ID.fullmatch(image_id):
            raise AssemblyError(f"Could not inspect the built image: {inspected.stderr.strip()}")
        receipt = {
            **provenance, "base_image_id": image, "image_id": image_id, "tag": tag,
            "dockerfile_sha256": _file_sha256(recipe), "pytest_plugin_sha256": _file_sha256(plugin),
        }
    result = output / "runtime-image.json"
    result.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, help="Full local base image ID.")
    parser.add_argument("--wheelhouse", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--replay", type=Path, required=True, help="The runtime verified-lock.json receipt.")
    parser.add_argument("--output", type=Path, required=True, help="Fresh directory for assembly evidence.")
    args = parser.parse_args()
    try:
        print(assemble_case_image(
            SandboxRunner(), image=args.image, wheels=args.wheelhouse, bundle=args.bundle,
            replay=args.replay, output=args.output,
        ))
    except (ValueError, OSError, SandboxError, tarfile.TarError) as error:
        parser.exit(1, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
