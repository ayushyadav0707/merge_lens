import hashlib
import subprocess

import pytest

from mergelens.analysis.revisions import RevisionError, describe_revision_change, resolve_revision, verify_snapshot
from mergelens.bench.reproduce import git_environment


@pytest.fixture(scope="module", params=("checkout", "bare"))
def toy_revisions(tmp_path_factory, request):
    tmp_path = tmp_path_factory.mktemp("revision")
    checkout = tmp_path / "checkout"
    checkout.mkdir()
    bare = request.param == "bare"
    repository = tmp_path / "git" if bare else checkout
    metadata = repository if bare else checkout / ".git"
    environment = git_environment() | {
        "GIT_AUTHOR_NAME": "MergeLens Toy",
        "GIT_AUTHOR_EMAIL": "toy@mergelens.invalid",
        "GIT_COMMITTER_NAME": "MergeLens Toy",
        "GIT_COMMITTER_EMAIL": "toy@mergelens.invalid",
        "GIT_AUTHOR_DATE": "2024-01-01T00:00:00+00:00",
        "GIT_COMMITTER_DATE": "2024-01-01T00:00:00+00:00",
    }

    def git(*arguments, initialized=True):
        scope = [f"--git-dir={metadata}", f"--work-tree={checkout}"] if initialized else []
        return subprocess.run(
            ["git", *scope, *arguments], cwd=checkout, env=environment, check=True,
            capture_output=True, text=True, timeout=30,
        ).stdout.strip()

    git("init", "--quiet", "--template=", "--object-format=sha1", "--initial-branch=main",
        *(["--bare", str(repository)] if bare else []), initialized=False)
    (checkout / "values.py").write_text("def value():\n    return 1\n", encoding="utf-8")
    (checkout / "test_values.py").write_text("from values import value\n", encoding="utf-8")
    (checkout / "grammar_sample.py").write_text("from values import value\n", encoding="utf-8")
    (checkout / "obsolete.txt").write_text("old\n", encoding="utf-8")
    git("add", "--all")
    git("commit", "--quiet", "--no-gpg-sign", "--no-verify", "-m", "base")
    base = git("rev-parse", "HEAD")

    (checkout / "values.py").write_text("# new header\n\ndef value():\n    return 2\n", encoding="utf-8")
    (checkout / "test_values.py").write_text("from extra import other\n", encoding="utf-8")
    (checkout / "extra.py").write_text("other = 1\n", encoding="utf-8")
    (checkout / "obsolete.txt").unlink()
    git("add", "--all")
    git("commit", "--quiet", "--no-gpg-sign", "--no-verify", "-m", "head")
    head = git("rev-parse", "HEAD")

    # Ranking must get imports from the base commit, even with a dirty checkout.
    (checkout / "test_values.py").write_text("invalid Python!\n", encoding="utf-8")
    (checkout / ".gitattributes").write_text("*.py -diff\n", encoding="utf-8")
    return repository, base, head


def test_revision_analysis_uses_committed_base_and_base_line_numbers(toy_revisions):
    repository, base, head = toy_revisions
    result = describe_revision_change(repository, "HEAD~1", "HEAD")
    assert (result.base_commit, result.head_commit) == (base, head)
    assert 2 in result.change.lines["values.py"]
    assert 4 not in result.change.lines["values.py"]
    assert result.change.symbols["values.py"] == {"value"}
    assert result.change.lines["extra.py"] == set()
    assert result.change.lines["obsolete.txt"] == {1}
    assert result.change.imports["test_values.py"] == {"values.py"}
    assert "extra.py" not in result.change.imports


def test_revision_analysis_has_no_changed_lines_for_identical_commits(toy_revisions):
    repository, base, _ = toy_revisions
    result = describe_revision_change(repository, base, base)
    assert result.change.lines == {}
    assert result.change.symbols == {}
    assert result.change.imports["test_values.py"] == {"values.py"}


def test_revision_analysis_excludes_only_named_unchanged_python_fixtures(toy_revisions):
    repository, base, head = toy_revisions
    assert "grammar_sample.py" in describe_revision_change(repository, base, head).change.imports
    result = describe_revision_change(repository, base, head, analysis_fixtures=("grammar_sample.py",))
    assert "grammar_sample.py" not in result.change.imports
    assert result.change.imports["test_values.py"] == {"values.py"}
    for path in ("test_values.py", "extra.py", "missing.py", "obsolete.txt"):
        with pytest.raises(RevisionError, match="tracked and unchanged"):
            describe_revision_change(repository, base, head, analysis_fixtures=(path,))


@pytest.mark.parametrize("revision", ["missing", "--help", "HEAD:values.py"])
def test_resolve_revision_rejects_noncommit_arguments(toy_revisions, revision):
    repository, _, _ = toy_revisions
    with pytest.raises(RevisionError, match="Unknown revision"):
        resolve_revision(repository, revision)


def test_revision_analysis_refuses_to_discover_a_parent_repository(tmp_path):
    with pytest.raises(RevisionError, match="Git repository"):
        resolve_revision(tmp_path, "HEAD")


def test_snapshot_verifies_only_the_pinned_repository_relative_link(tmp_path):
    docs = tmp_path / "docs"
    docs.mkdir()
    link = docs / "generated.md"
    target = "_build/generated.md"
    link.symlink_to(target)
    blob = hashlib.sha1(f"blob {len(target)}\0{target}".encode()).hexdigest()
    assert verify_snapshot(tmp_path, {"docs/generated.md": (None, blob)}) == []
    link.unlink()
    outside = "../../external.md"
    link.symlink_to(outside)
    blob = hashlib.sha1(f"blob {len(outside)}\0{outside}".encode()).hexdigest()
    with pytest.raises(RevisionError, match="inside the snapshot"):
        verify_snapshot(tmp_path, {"docs/generated.md": (None, blob)})


def test_revision_analysis_disables_lazy_fetch_and_external_diff(toy_revisions, monkeypatch):
    repository, base, head = toy_revisions
    original_run = subprocess.run
    seen = []

    def checked(arguments, **kwargs):
        assert kwargs["env"]["GIT_NO_LAZY_FETCH"] == "1"
        assert kwargs["env"]["GIT_ALLOW_PROTOCOL"] == ""
        if "diff" in arguments:
            assert "--no-ext-diff" in arguments
            assert "--no-textconv" in arguments
        seen.append(arguments)
        return original_run(arguments, **kwargs)

    monkeypatch.setattr(subprocess, "run", checked)
    describe_revision_change(repository, base, head)
    assert any("diff" in arguments for arguments in seen)
