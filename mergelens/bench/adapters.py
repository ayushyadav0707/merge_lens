"""Dataset extension point for benchmark records and reverse reproduction."""

from pathlib import Path
from typing import TYPE_CHECKING, Protocol, TypeVar

from mergelens.bench.reproduce import case_record

if TYPE_CHECKING:
    from mergelens.bench.case import CaseOutcome
    from mergelens.bench.manifest import CaseRecord

CaseInput = TypeVar("CaseInput", contravariant=True)


class DatasetAdapter(Protocol[CaseInput]):
    def adapt(self, case: CaseInput) -> tuple["CaseRecord", Path]:
        """Return an observed record and the fix patch path for reverse application."""


def observed_case_record(case: "CaseOutcome") -> "CaseRecord":
    baseline = case.baseline
    return case_record(
        case.case.identity, case.applied, exclusion=case.exclusion,
        stable=len(baseline.stable) if baseline else None,
        flaky=len(baseline.flaky) if baseline else None,
        baseline_failing=len(baseline.baseline_failing) if baseline else None,
        preexisting=sum(test.preexisting for test in case.records) if baseline else None,
    )


class ToyAdapter:
    """Use the generated case's existing patch and benchmark observations."""

    def adapt(self, case: "CaseOutcome") -> tuple["CaseRecord", Path]:
        return observed_case_record(case), case.case.patch
