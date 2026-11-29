import hashlib
import json
import tarfile
from io import BytesIO

import pytest


def sha(contents):
    return hashlib.sha256(contents).hexdigest()


@pytest.mark.parametrize("damage", [None, "image", "blob", "path"])
def test_local_oci_layout_is_bound_to_the_image_id(tmp_path, damage):
    from scripts.assemble_case_image import AssemblyError, extract_oci_image

    blob = b'{"schemaVersion":2,"manifests":[]}'
    image = "sha256:" + sha(blob)
    members = {
        "oci-layout": b'{"imageLayoutVersion":"1.0.0"}',
        "index.json": json.dumps({"schemaVersion": 2, "manifests": [{"digest": image}]}).encode(),
        "blobs/sha256/" + sha(blob): blob if damage != "blob" else b"changed",
    }
    if damage == "path":
        members["../spilled"] = b"unwanted"
    archive = tmp_path / "image.tar"
    with tarfile.open(archive, "w") as stream:
        for name, contents in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(contents)
            stream.addfile(info, BytesIO(contents))
    output = tmp_path / "layout"
    target = "sha256:" + "0" * 64 if damage == "image" else image
    if damage:
        with pytest.raises(AssemblyError):
            extract_oci_image(archive, output, target)
        assert not (tmp_path / "spilled").exists()
        return
    extract_oci_image(archive, output, target)
    assert (output / ("blobs/sha256/" + sha(blob))).read_bytes() == blob


@pytest.mark.parametrize("damage", [None, "wheel", "lock", "replay", "base"])
def test_runtime_stage_uses_the_exact_verified_closure(tmp_path, damage):
    from scripts.assemble_case_image import AssemblyError, stage_runtime

    image = "sha256:" + "1" * 64
    target = {"image_id": image}
    wheels = tmp_path / "wheels"
    wheels.mkdir()
    wheel = wheels / "fixture-1.0-py3-none-any.whl"
    wheel.write_bytes(b"selected")
    (wheels / "unselected-1.0-py3-none-any.whl").write_bytes(b"unselected")
    artifact = {"name": "fixture", "version": "1.0", "filename": wheel.name, "sha256": sha(wheel.read_bytes())}
    lock = f"fixture==1.0 --hash=sha256:{artifact['sha256']}\n".encode("ascii")
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    (bundle / "requirements.lock").write_bytes(lock)
    (bundle / "wheel-lock.json").write_text(json.dumps({
        "version": 1, "target": target, "lock_sha256": sha(lock), "wheels": [artifact],
    }))
    replay = tmp_path / "verified-lock.json"
    replay.write_text(json.dumps({"target": target, "lock_sha256": sha(lock), "wheel_count": 1}))
    if damage == "wheel":
        wheel.write_bytes(b"changed")
    if damage == "lock":
        (bundle / "requirements.lock").write_bytes(lock + b"\n")
    if damage == "replay":
        replay.write_text(json.dumps({"target": target, "lock_sha256": "0" * 64, "wheel_count": 1}))
    if damage == "base":
        image = "sha256:" + "2" * 64
    context = tmp_path / "context"
    if damage:
        with pytest.raises(AssemblyError):
            stage_runtime(context, wheels, bundle, replay, image)
        return
    result = stage_runtime(context, wheels, bundle, replay, image)
    assert result["lock_sha256"] == sha(lock)
    assert list(path.name for path in (context / "wheels").iterdir()) == [wheel.name]
    assert (context / "requirements.lock").read_bytes() == lock
