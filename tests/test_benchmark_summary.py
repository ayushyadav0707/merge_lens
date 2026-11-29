from dataclasses import asdict

import pytest

from mergelens.bench.plan import FROZEN_PLAN_HASH
from mergelens.evalkit import Metrics
from mergelens.rankers import ChangedFileRanker, CoverageRanker, RandomRanker
from mergelens.report.benchmark import summarize_benchmark


def _case(issue, status, setting_b=None):
    def setting(value):
        return {
            "positives": int(value is not None),
            "rankers": {
                name: {
                    "apfd_exact": value,
                    "metrics": asdict(Metrics(None, None, None, None, None)),
                }
                for name in (RandomRanker.name, ChangedFileRanker.name, CoverageRanker.name)
            },
        }

    return {
        "source_run": {"run_id": f"run-{issue}", "plan_hash": FROZEN_PLAN_HASH},
        "case": {"project": "black", "case_id": f"black-{issue}", "status": status},
        "data": "REAL DATA",
        "cost": {},
        "settings": {"A": setting(None), "B": setting(setting_b)} if setting_b else {},
    }


def test_benchmark_summary_keeps_exclusions_and_undefined_settings():
    accepted = _case(111, "accepted", "3/4")
    excluded = _case(112, "excluded")
    pooled = summarize_benchmark([excluded, accepted])["pooled"]
    assert pooled["runs"] == ["run-111", "run-112"]
    assert pooled["accepted"] == 1
    assert pooled["settings"]["A"]["undefined_apfd"] == 2
    assert pooled["settings"]["B"]["positive_cases"] == 1
    assert pooled["settings"]["B"]["rankers"][CoverageRanker.name]["apfd"]["mean"] == 0.75


def test_benchmark_summary_rejects_duplicate_and_historical_cases():
    case = _case(111, "accepted", "3/4")
    with pytest.raises(ValueError, match="one finalized attempt"):
        summarize_benchmark([case, case])
    case["source_run"]["plan_hash"] = None
    with pytest.raises(ValueError, match="frozen analysis plan"):
        summarize_benchmark([case])
