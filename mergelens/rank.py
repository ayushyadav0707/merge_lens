"""Rank an existing test suite from local, fixed-revision artifacts."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from mergelens.analysis import Change
from mergelens.analysis.revisions import RevisionError, describe_revision_change
from mergelens.features import RankingTest
from mergelens.features.stored import StoredInputError, load_benchmark_inputs
from mergelens.rankers import ChangedFileRanker, CoverageRanker, RandomRanker, RankedTest, Ranker


class RankError(ValueError):
    """Stored inputs or revisions could not produce a complete ranking."""


@dataclass(frozen=True)
class RankReport:
    base_commit: str
    head_commit: str
    ranker: str
    tests: tuple[RankedTest, ...]


def rank_all(change: Change, tests: Sequence[RankingTest], ranker: Ranker) -> tuple[RankedTest, ...]:
    """Require one explained rank per collected test and use CLI tie-breaking."""
    if not tests:
        raise RankError("Stored test list is empty")
    expected = {test.record.test_id for test in tests}
    if len(expected) != len(tests):
        raise RankError("Stored test list contains duplicate identifiers")

    ranked = ranker.rank(change, tests)
    if len(ranked) != len(tests) or {entry[0] for entry in ranked} != expected:
        raise RankError("Ranking must be a permutation of the stored tests")
    if any(not reasons or any(not reason.strip() for reason in reasons) for _, _, reasons in ranked):
        raise RankError("Every ranked test needs a nonblank reason")

    return tuple(sorted(ranked, key=lambda entry: (-entry[1], entry[0])))


def rank_repository(
    repository: Path,
    base: str,
    head: str,
    *,
    ranker_name: str = "coverage-based",
    stored_data: Path | None = None,
    analysis_fixtures: tuple[str, ...] = (),
) -> RankReport:
    """Rank a Git change using saved base coverage and test records."""
    rankers: dict[str, Ranker] = {
        "coverage-based": CoverageRanker(),
        "changed-file": ChangedFileRanker(),
        "random": RandomRanker(417),
    }
    if ranker_name not in rankers:
        raise RankError(f"Unknown ranker {ranker_name!r}. Choose {', '.join(rankers)}.")

    directory = stored_data if stored_data is not None else repository.parent
    try:
        revisions = describe_revision_change(repository, base, head, analysis_fixtures=analysis_fixtures)
        tests = load_benchmark_inputs(directory, base_commit=revisions.base_commit)
    except (RevisionError, StoredInputError) as error:
        raise RankError(str(error)) from error

    entries = rank_all(revisions.change, tests, rankers[ranker_name])
    return RankReport(revisions.base_commit, revisions.head_commit, ranker_name, entries)
