"""Validated benchmark case records and their append-only JSONL manifest."""

import json
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from fcntl import LOCK_EX, LOCK_SH, flock
from io import BytesIO
from os import SEEK_END
from pathlib import Path
from typing import BinaryIO, Literal


ALLOWED_EXCLUSION_REASONS = frozenset({
    "install failed",
    "patch did not apply",
    "no failing test",
    "suite unstable",
    "timeout",
})


@dataclass(frozen=True)
class CaseRecord:
    """One benchmark case, with fields declared in manifest order."""

    case_id: str
    source: str
    source_revision: str
    project: str
    fixed_commit: str
    buggy_commit: str
    python_version: str | None
    lockfile_hash: str | None
    image_digest: str | None
    reverse_patch_applies: bool | None
    stable_count: int | None
    flaky_count: int | None
    baseline_failing_count: int | None
    preexisting_count: int | None
    status: Literal["accepted", "excluded"]
    exclusion_reason: str | None

    def __post_init__(self) -> None:
        if self.status not in ("accepted", "excluded"):
            raise ValueError("status must be 'accepted' or 'excluded'")
        excluded = self.status == "excluded"

        if excluded:
            if (
                not isinstance(self.exclusion_reason, str)
                or self.exclusion_reason not in ALLOWED_EXCLUSION_REASONS
            ):
                allowed = ", ".join(sorted(ALLOWED_EXCLUSION_REASONS))
                raise ValueError(f"exclusion_reason must be one of: {allowed}")
        elif self.exclusion_reason is not None:
            raise ValueError("exclusion_reason must be null for an accepted case")

        identity_fields = (
            "case_id",
            "source",
            "source_revision",
            "project",
            "fixed_commit",
            "buggy_commit",
        )
        environment_fields = ("python_version", "lockfile_hash", "image_digest")
        for name in (*identity_fields, *environment_fields):
            value = getattr(self, name)
            if value is None and excluded and name in environment_fields:
                continue
            if not isinstance(value, str) or not value:
                raise ValueError(f"{name} must be a nonempty string")

        if not (excluded and self.reverse_patch_applies is None) and (
            type(self.reverse_patch_applies) is not bool
        ):
            raise ValueError("reverse_patch_applies must be a boolean")
        if not excluded and self.reverse_patch_applies is False:
            raise ValueError("reverse_patch_applies must be true for an accepted case")

        for name in ("stable_count", "flaky_count", "baseline_failing_count", "preexisting_count"):
            value = getattr(self, name)
            if value is None and excluded:
                continue
            if type(value) is not int or value < 0:
                raise ValueError(f"{name} must be a nonnegative integer")


def _reject_json_constant(constant: str) -> None:
    raise ValueError(f"invalid JSON constant {constant!r}")


def _unique_json_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError(f"duplicate JSON key: {key!r}")
        fields[key] = value
    return fields


def _read_records(manifest: BinaryIO) -> Iterator[CaseRecord]:
    seen_case_ids: set[str] = set()
    for line_number, line in enumerate(manifest, start=1):
        try:
            fields = json.loads(
                line.decode("utf-8"),
                object_pairs_hook=_unique_json_object,
                parse_constant=_reject_json_constant,
            )
            if not isinstance(fields, dict):
                raise ValueError("expected a JSON object")
            record = CaseRecord(**fields)
            if record.case_id in seen_case_ids:
                raise ValueError(f"duplicate case_id: {record.case_id!r}")
            seen_case_ids.add(record.case_id)
        except (TypeError, ValueError, RecursionError) as error:
            raise ValueError(f"line {line_number}: {error}") from error
        yield record


def parse_manifest_snapshot(contents: bytes) -> list[CaseRecord]:
    """Read records from the same archive bytes used for provenance."""
    return list(_read_records(BytesIO(contents)))


def read_manifest(path: str | Path) -> list[CaseRecord]:
    """Read unique, validated cases in manifest order."""
    with Path(path).open("rb") as manifest:
        flock(manifest.fileno(), LOCK_SH)
        return list(_read_records(manifest))


def append_case(path: str | Path, case: CaseRecord) -> None:
    """Append a case with a unique ID, creating the manifest if needed."""
    if type(case) is not CaseRecord:
        raise TypeError("case must be a CaseRecord")
    line = (json.dumps(asdict(case), separators=(",", ":")) + "\n").encode("utf-8")

    with Path(path).open("a+b") as manifest:
        flock(manifest.fileno(), LOCK_EX)
        manifest.seek(0)
        for existing in _read_records(manifest):
            if existing.case_id == case.case_id:
                raise ValueError(f"duplicate case_id: {case.case_id!r}")

        if manifest.tell():
            manifest.seek(-1, SEEK_END)
            if manifest.read(1) != b"\n":
                line = b"\n" + line
        manifest.write(line)
