"""Reintroduce a toy bug in a disposable copy of the fixed checkout."""

import os
import shutil
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mergelens.bench.manifest import CaseRecord


@dataclass(frozen=True)
class CaseIdentity:
    case_id: str
    source: str
    source_revision: str
    project: str
    fixed_commit: str
    buggy_commit: str
    python_version: str | None
    lockfile_hash: str | None
    image_digest: str | None


@dataclass(frozen=True)
class Reproduction:
    applied: bool
    details: str


def git_environment() -> dict[str, str]:
    """Isolate toy Git invocations from host repository overrides and hooks."""
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    return env | {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}


def reproduce(
    fixed: Path, fix_patch: Path | bytes, destination: Path, *, verified_symlinks: frozenset[str] = frozenset(),
) -> Reproduction:
    fixed = fixed.resolve(strict=True)
    patch = fix_patch.read_bytes() if isinstance(fix_patch, Path) else fix_patch
    destination = destination.resolve()
    if destination.is_relative_to(fixed) or fixed.is_relative_to(destination):
        raise ValueError("fixed and reverse-patched directories must be disjoint")
    if destination.exists():
        raise FileExistsError(destination)
    links = {path.relative_to(fixed).as_posix() for path in fixed.rglob("*") if path.is_symlink()}
    if links != verified_symlinks:
        raise ValueError("checkout contains unverified symbolic links")

    with TemporaryDirectory(dir=destination.parent, prefix="reverse-") as staging:
        tree = Path(staging) / "tree"
        shutil.copytree(fixed, tree, symlinks=True,
                        ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache"))
        env = git_environment() | {"GIT_CEILING_DIRECTORIES": str(tree.parent)}
        for check in (["--check"], []):
            result = subprocess.run(
                ["git", "apply", "--reverse", *check, "--", "-"],
                cwd=tree, env=env, input=patch, capture_output=True, timeout=30,
            )
            if result.returncode:
                return Reproduction(False, result.stderr.decode("utf-8", "replace").strip())
        tree.rename(destination)
    return Reproduction(True, "")


def case_record(
    identity: CaseIdentity,
    applied: bool | None,
    *,
    exclusion: str | None = None,
    stable: int | None = None,
    flaky: int | None = None,
    baseline_failing: int | None = None,
    preexisting: int | None = None,
) -> "CaseRecord":
    from mergelens.bench.manifest import CaseRecord

    return CaseRecord(
        **asdict(identity), reverse_patch_applies=applied, stable_count=stable, flaky_count=flaky,
        baseline_failing_count=baseline_failing, preexisting_count=preexisting,
        status="excluded" if exclusion else "accepted", exclusion_reason=exclusion,
    )


def write_case(
    manifest: Path,
    identity: CaseIdentity,
    applied: bool | None,
    *,
    exclusion: str | None = None,
    stable: int | None = None,
    flaky: int | None = None,
    baseline_failing: int | None = None,
    preexisting: int | None = None,
) -> None:
    from mergelens.bench.manifest import append_case

    append_case(manifest, case_record(
        identity, applied, exclusion=exclusion, stable=stable, flaky=flaky,
        baseline_failing=baseline_failing, preexisting=preexisting,
    ))
