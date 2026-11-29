"""Save and load the fixed-state ranking inputs of a toy case."""

import json
import re
from collections.abc import Sequence
from hashlib import sha256
from pathlib import Path, PurePosixPath

from mergelens.bench.collection import CollectionError, parse_coverage_contexts
from mergelens.bench.records import TestRecord, encode_record_snapshot, parse_record_snapshot, unique_json_object
from mergelens.features import RankingTest


_COVERAGE = Path("observations/coverage/coverage.json")
_HISTORY = Path("tests.jsonl")
_PROVENANCE = Path("rank-inputs.json")
_PROVENANCE_VERSION = 1
_GIT_OBJECT_ID = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")
_SHA256 = re.compile(r"[0-9a-f]{64}")


class StoredInputError(ValueError):
    """The saved coverage or test history is missing or invalid."""


def _case_root(case_directory: Path) -> Path:
    if case_directory.is_symlink():
        raise StoredInputError(f"symbolic link for stored ranking case: {case_directory}")
    return case_directory.resolve()


def _artifact(root: Path, relative: Path, kind: str, *, hint: str = "") -> Path:
    path = root
    for part in relative.parts:
        path = path / part
        if path.is_symlink():
            raise StoredInputError(f"symbolic link in stored {kind} input: {path}")
    if not path.is_file():
        raise StoredInputError(f"missing stored {kind} file: {path}{hint}")
    return path


def _read_provenance(path: Path) -> dict:
    try:
        provenance = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_json_object)
    except (OSError, ValueError, RecursionError) as error:
        raise StoredInputError(f"invalid stored ranking input provenance: {error}") from error
    if isinstance(provenance, dict) and "coverage_scope" in provenance:
        raise StoredInputError("Ranking a Git diff requires full base coverage. This archive has case-scoped coverage.")
    if (
        not isinstance(provenance, dict)
        or provenance.keys() != {"version", "base_commit", "coverage_sha256", "test_history_sha256"}
        or type(provenance["version"]) is not int
        or provenance["version"] != _PROVENANCE_VERSION
        or not isinstance(provenance["base_commit"], str)
        or not _GIT_OBJECT_ID.fullmatch(provenance["base_commit"])
        or any(
            not isinstance(provenance[key], str) or not _SHA256.fullmatch(provenance[key])
            for key in ("coverage_sha256", "test_history_sha256")
        )
    ):
        raise StoredInputError(f"invalid stored ranking input provenance: {path}")
    return provenance


def _read_bytes(path: Path, kind: str) -> bytes:
    try:
        return path.read_bytes()
    except OSError as error:
        raise StoredInputError(f"could not read stored {kind}: {error}") from error


def _verified_bytes(path: Path, kind: str, expected_sha256: str) -> bytes:
    contents = _read_bytes(path, kind)
    if sha256(contents).hexdigest() != expected_sha256:
        raise StoredInputError(f"stored {kind} hash mismatch: {path}")
    return contents


def save_benchmark_inputs(
    case_directory: Path, base_commit: str, records: Sequence[TestRecord], *, coverage_scope: tuple[str, ...] = (),
) -> None:
    """Bind new ranking inputs to the commit used for fixed-state collection."""
    if not isinstance(base_commit, str) or not _GIT_OBJECT_ID.fullmatch(base_commit):
        raise StoredInputError("ranking input base_commit must be a full Git object ID")
    root = _case_root(case_directory)
    provenance = root / _PROVENANCE
    if provenance.exists() or provenance.is_symlink():
        raise StoredInputError(f"stored ranking input provenance already exists: {provenance}")

    coverage = _artifact(root, _COVERAGE, "coverage")
    history_data = encode_record_snapshot(records)
    binding = {
        "version": _PROVENANCE_VERSION,
        "base_commit": base_commit,
        "coverage_sha256": sha256(_read_bytes(coverage, "coverage")).hexdigest(),
        "test_history_sha256": sha256(history_data).hexdigest(),
    }
    if coverage_scope:
        binding["coverage_scope"] = list(coverage_scope)
    try:
        with (root / _HISTORY).open("xb") as history:
            history.write(history_data)
        with provenance.open("xb") as sidecar:
            sidecar.write((json.dumps(binding, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8"))
    except FileExistsError as error:
        raise StoredInputError(f"stored ranking input already exists: {error.filename}") from error
    except OSError as error:
        raise StoredInputError(f"could not save stored ranking inputs: {error}") from error


def load_benchmark_inputs(case_directory: Path, *, base_commit: str) -> tuple[RankingTest, ...]:
    """Read the coverage export and complete collected-test history for a toy case."""
    root = _case_root(case_directory)
    coverage = _artifact(root, _COVERAGE, "coverage")
    history = _artifact(root, _HISTORY, "test history")
    provenance = _read_provenance(_artifact(
        root, _PROVENANCE, "ranking input provenance", hint=". Please regenerate the toy benchmark.",
    ))
    if provenance["base_commit"] != base_commit:
        raise StoredInputError(
            f"stored coverage was collected at {provenance['base_commit']}, which differs from the base revision "
            f"{base_commit}."
        )
    coverage_data = _verified_bytes(coverage, "coverage", provenance["coverage_sha256"])
    history_data = _verified_bytes(history, "test history", provenance["test_history_sha256"])
    try:
        records = parse_record_snapshot(history_data, TestRecord)
    except ValueError as error:
        raise StoredInputError(f"invalid stored test history: {error}") from error
    if not records:
        raise StoredInputError(f"empty stored test list: {history}")
    if len({record.case_id for record in records}) != 1:
        raise StoredInputError(f"stored test history contains more than one case: {history}")

    for record in records:
        file, separator, name = record.test_id.partition("::")
        path = PurePosixPath(file)
        if (
            not separator or not name or file != record.file or not path.parts
            or path.is_absolute() or ".." in path.parts or "\\" in file or path.as_posix() != file
        ):
            raise StoredInputError(f"invalid stored test ID or file: {record.test_id!r}")

    try:
        lines = parse_coverage_contexts(coverage_data, (record.test_id for record in records))
    except CollectionError as error:
        raise StoredInputError(f"invalid stored coverage: {error}") from error
    return tuple(RankingTest(record, lines[record.test_id])
                 for record in sorted(records, key=lambda record: record.test_id))
