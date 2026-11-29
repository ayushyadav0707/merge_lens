import shutil
from pathlib import Path

import pytest

from mergelens.bench.reproduce import CaseIdentity, reproduce, write_case


FIXTURE = Path(__file__).parent / "fixtures" / "toy"
IDENTITY = CaseIdentity(
    "toy/tax", "toy", "1" * 40, "toy", "2" * 40, "3" * 40,
    "3.11", "4" * 64, "sha256:" + "5" * 64,
)


def test_reverse_applies_in_copy_only(tmp_path):
    destination = tmp_path / "buggy"
    result = reproduce(FIXTURE, FIXTURE / "add-tax.fix.patch", destination)
    assert result.applied is True
    assert (destination / "toy_math.py").read_text().count("amount + 1") == 1
    assert "amount + 2" in (FIXTURE / "toy_math.py").read_text()
    with pytest.raises(FileExistsError):
        reproduce(FIXTURE, FIXTURE / "add-tax.fix.patch", destination)


def test_bad_patch_excludes_without_partial_checkout(tmp_path):
    patch = tmp_path / "invalid.patch"
    patch.write_text("not a patch")
    destination = tmp_path / "buggy"
    result = reproduce(FIXTURE, patch, destination)
    assert not result.applied
    assert "patch" in result.details
    assert not destination.exists()


def test_reversal_preserves_only_explicitly_verified_links(tmp_path):
    fixed = shutil.copytree(FIXTURE, tmp_path / "fixed")
    (fixed / "guide.md").symlink_to("generated.md")
    patch = fixed / "add-tax.fix.patch"
    with pytest.raises(ValueError, match="symbolic links"):
        reproduce(fixed, patch, tmp_path / "buggy")
    result = reproduce(fixed, patch, tmp_path / "buggy", verified_symlinks=frozenset({"guide.md"}))
    assert result.applied
    assert (tmp_path / "buggy" / "guide.md").readlink() == Path("generated.md")


def test_never_copies_directory_into_itself(tmp_path):
    fixed = shutil.copytree(FIXTURE, tmp_path / "fixed")
    with pytest.raises(ValueError, match="disjoint"):
        reproduce(fixed, fixed / "add-tax.fix.patch", fixed / "buggy")


def test_failed_patch_is_recorded_in_the_accepted_manifest_schema(tmp_path):
    pytest.importorskip("fcntl")
    from mergelens.bench.manifest import read_manifest

    patch = tmp_path / "invalid.patch"
    patch.write_text("not a patch")
    result = reproduce(FIXTURE, patch, tmp_path / "buggy")
    manifest = tmp_path / "cases.jsonl"
    write_case(manifest, IDENTITY, result.applied, exclusion="patch did not apply")
    [case] = read_manifest(manifest)
    assert case.case_id == "toy/tax"
    assert case.exclusion_reason == "patch did not apply"
    assert case.reverse_patch_applies is False
