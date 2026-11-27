"""Report exact pytest node IDs and phase results to the mounted scratch folder."""

import json
from pathlib import Path

collected = []
reports = {}


def pytest_collection_finish(session):
    collected[:] = [item.nodeid for item in session.items]


def pytest_runtest_logreport(report):
    outcome = "skipped" if hasattr(report, "wasxfail") else report.outcome
    reports.setdefault(report.nodeid, []).append([report.when, outcome, report.duration])


def pytest_sessionfinish(session):
    with Path("/scratch/tests.json").open("x", encoding="utf-8") as output:
        json.dump({"collected": collected, "reports": reports}, output, allow_nan=False)
