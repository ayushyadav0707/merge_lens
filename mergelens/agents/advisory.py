"""Run the read-only Change Analyst and sandboxed Test Verifier."""

import re
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Protocol, TypedDict

from mergelens.analysis.revisions import revision_files, verify_snapshot
from mergelens.bench.case import _CaseRunner
from mergelens.bench.collection import collect_observations
from mergelens.rank import RankReport, rank_repository
from mergelens.runner import SandboxRunner


MAX_VERIFICATION_TESTS = 20
_NOTES = {
    "changed_coverage": "Review the highest-ranked tests and their coverage reasons first.",
    "limited_coverage": "Review the changed code alongside the complete test suite.",
}


@dataclass(frozen=True)
class ReviewFacts:
    ranked_tests: int
    has_changed_coverage: bool


class AdvisoryModel(Protocol):
    def choose_note(self, facts: ReviewFacts) -> str: ...


class OfflineModel:
    """Select a predefined note without a model service."""

    def choose_note(self, facts: ReviewFacts) -> str:
        return "changed_coverage" if facts.has_changed_coverage else "limited_coverage"


@dataclass(frozen=True)
class VerificationRequest:
    snapshot: Path
    image: str
    tests: tuple[str, ...]

    def __post_init__(self) -> None:
        if not re.fullmatch(r"sha256:[0-9a-f]{64}", self.image):
            raise ValueError("Verification requires an exact local image ID")
        if type(self.tests) is not tuple or not 1 <= len(self.tests) <= MAX_VERIFICATION_TESTS:
            raise ValueError(f"Choose between 1 and {MAX_VERIFICATION_TESTS} ranked test IDs")
        if any(not isinstance(test, str) or "::" not in test or "\0" in test for test in self.tests):
            raise ValueError("Verification requires pytest node IDs")
        if len(set(self.tests)) != len(self.tests):
            raise ValueError("Verification requires unique test IDs")


@dataclass(frozen=True)
class AdvisoryReport:
    ranking: RankReport
    note: str
    verification: dict[str, str] | None
    advisory_only: bool = True


class _State(TypedDict, total=False):
    ranking: RankReport
    note: str
    verification: dict[str, str] | None


def _verify_tests(repository: Path, head: str, request: VerificationRequest) -> dict[str, str]:
    verify_snapshot(request.snapshot, revision_files(repository, head))
    runner = _CaseRunner(SandboxRunner(), request.image)
    with TemporaryDirectory(prefix="mergelens-advisory-") as temporary:
        observations = collect_observations(
            runner, request.snapshot, Path(temporary) / "observations", tests=request.tests,
        )
    return {test: observations[test].outcome for test in request.tests}


def run_advisory(
    repository: Path,
    base: str,
    head: str,
    *,
    stored_data: Path,
    analysis_fixtures: tuple[str, ...] = (),
    verification: VerificationRequest | None = None,
    model: AdvisoryModel | None = None,
) -> AdvisoryReport:
    """Analyze one pinned diff and optionally verify an explicit selection of its tests."""
    from langgraph.graph import END, START, StateGraph
    from langsmith import tracing_context

    adapter = model if model is not None else OfflineModel()

    def analyze(_: _State) -> _State:
        ranking = rank_repository(repository, base, head, stored_data=stored_data,
                                  analysis_fixtures=analysis_fixtures)
        facts = ReviewFacts(len(ranking.tests), any(score > 0 for _, score, _ in ranking.tests))
        selected = adapter.choose_note(facts)
        if type(selected) is not str or selected not in _NOTES:
            raise ValueError("Advisory model output must select a predefined note")
        return {"ranking": ranking, "note": _NOTES[selected]}

    def verify(state: _State) -> _State:
        if verification is None:
            return {"verification": None}
        ranking = state["ranking"]
        if not set(verification.tests).issubset(test for test, _, _ in ranking.tests):
            raise ValueError("Only test IDs in the original ranking can be verified")
        return {"verification": _verify_tests(repository, ranking.head_commit, verification)}

    graph = StateGraph(_State)
    graph.add_node("change_analyst", analyze)
    graph.add_node("test_verifier", verify)
    graph.add_edge(START, "change_analyst")
    graph.add_edge("change_analyst", "test_verifier")
    graph.add_edge("test_verifier", END)
    with tracing_context(enabled=False):
        result = graph.compile().invoke({}, config={"recursion_limit": 4})
    return AdvisoryReport(result["ranking"], result["note"], result["verification"])
