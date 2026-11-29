import json
from pathlib import Path

import pytest

from mergelens.bench.collection import collect_fixed
from mergelens.runner import SandboxResult, SandboxStatus


@pytest.mark.parametrize("include_paths", [(), ("pkg.py",)])
@pytest.mark.parametrize("modules", [(), ("tests/test_example.py",)])
def test_collects_exact_node_ids_durations_and_contexts(tmp_path, include_paths, modules):
    repository = tmp_path / "fixed"
    repository.mkdir()
    node = "tests/test_example.py::TestThing::test_case[odd|name]"
    calls = []

    class Runner:
        def run(self, command, repo, output, *, artifacts, **kwargs):
            calls.append(command)
            assert repo == repository
            output.mkdir()
            if command[0] == "pytest":
                (output / "tests.json").write_text(json.dumps({
                    "collected": [node],
                    "reports": {node: [["setup", "passed", 0.1], ["call", "passed", 0.2],
                                       ["teardown", "passed", 0.1]]},
                }))
                (output / ".coverage").write_bytes(b"raw database")
                assert "--cov-context=test" in command
                if modules:
                    assert command[-2:] == ["--", "tests/test_example.py"]
            else:
                assert kwargs["inputs"][".coverage"].read_bytes() == b"raw database"
                expected = ["coverage", "json", "--show-contexts", "-o", "/scratch/coverage.json"]
                if include_paths:
                    expected.extend(("--include", "/repo/pkg.py"))
                assert command == expected
                (output / "coverage.json").write_text(json.dumps({"files": {
                    "/repo/pkg.py": {"contexts": {"3": [node + "|run"], "4": [node + "|setup"], "5": [""]}},
                    "/usr/local/lib/other.py": {"contexts": {"2": [node + "|run"]}},
                }}))
            return SandboxResult(SandboxStatus.COMPLETED, 0, "", "")

    options = {"include_paths": include_paths} if include_paths else {}
    if modules:
        options["modules"] = modules
    collection = collect_fixed(Runner(), repository, tmp_path, **options)
    assert [command[0] for command in calls] == ["pytest", "coverage"]
    assert collection.observations[node].duration_s == 0.4
    assert collection.lines[node] == {"pkg.py": frozenset({3, 4})}
