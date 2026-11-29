import json

from scripts.run_benchmark_case import read_case_inputs


def test_benchmark_command_resolves_manifest_paths_and_fixture_consumers(tmp_path):
    config = tmp_path / "case.json"
    config.write_text(json.dumps({
        "identity": {
            "case_id": "black-111", "source": "PyBugHive", "source_revision": "fixture",
            "project": "black", "fixed_commit": "a" * 40, "buggy_commit": "b" * 40,
            "python_version": "3.7.17", "lockfile_hash": "c" * 64, "image_digest": "sha256:" + "d" * 64,
        },
        "repository": "git", "fixed": "fixed", "buggy_reference": "buggy",
        "patch": "forward.patch", "lockfile": "requirements.lock",
        "preserve_test_data": {"tests/data.txt": ["tests/test_data.py::test_data"]},
        "suite_modules": ["tests/test_data.py"],
        "coverage_for_changed_python": True,
    }), encoding="utf-8")
    case, lockfile = read_case_inputs(config, tmp_path / "run")
    assert case.identity.case_id == "black-111"
    assert case.repository == tmp_path / "git" and case.patch == tmp_path / "forward.patch"
    assert lockfile == tmp_path / "requirements.lock"
    assert case.preserve_test_data == (("tests/data.txt", ("tests/test_data.py::test_data",)),)
    assert case.suite_modules == ("tests/test_data.py",)
    assert case.coverage_for_changed_python is True
