"""Archive one offline pilot attempt from supplied local case inputs."""

import re
from dataclasses import replace
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from mergelens.bench.adapters import observed_case_record
from mergelens.bench.case import RANK_SEED, CaseOutcome, StagedCase, run_case
from mergelens.bench.manifest import append_case
from mergelens.bench.records import RunRecord, append_record
from mergelens.runner import SandboxRunner


def run_staged_pilot(
    runner: SandboxRunner,
    case: StagedCase,
    *,
    run_id: str,
    revision: str,
    lockfile: Path,
) -> CaseOutcome:
    """Run against an exact prebuilt local image and write a fresh attempt archive."""
    identity = case.identity
    image = identity.image_digest
    if not isinstance(image, str) or not re.fullmatch(r"sha256:[0-9a-f]{64}", image):
        raise ValueError("A staged pilot requires an exact local image ID")
    for name in ("case_id", "source", "source_revision", "project", "fixed_commit", "buggy_commit", "python_version"):
        value = getattr(identity, name)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"Missing staged case identity field {name!r}")
    for file in (case.patch, lockfile):
        if not file.is_file():
            raise ValueError(f"Expected a regular file for staged input {file}")

    if case.directory.is_symlink():
        raise ValueError("Pilot output must be a fresh directory outside the staged inputs")
    output = case.directory.resolve()
    for path in (case.repository, case.fixed, case.buggy_reference, case.patch, lockfile):
        source = path.resolve()
        if output.is_relative_to(source) or source.is_relative_to(output):
            raise ValueError("The pilot output and staged inputs must be disjoint")
    if sha256(lockfile.read_bytes()).hexdigest() != identity.lockfile_hash:
        raise ValueError("The staged lockfile hash differs from the pinned case identity")

    start = datetime.now(UTC).isoformat()
    run = RunRecord(run_id, revision, None, {"random": RANK_SEED}, start, start)
    output.mkdir(parents=True)
    outcome = run_case(runner, case, run_id)
    append_case(output / "cases.jsonl", observed_case_record(outcome))
    append_record(output / "run.jsonl", replace(run, end_time=datetime.now(UTC).isoformat()))
    return outcome
