"""Read a local Git diff using the line coordinates of committed base coverage."""

import ast
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from mergelens.analysis import Change, _describe_change, reverse_changed_lines
from mergelens.bench.reproduce import git_environment


class RevisionError(ValueError):
    """A local repository or revision could not be used for ranking."""


@dataclass(frozen=True)
class RevisionChange:
    base_commit: str
    head_commit: str
    change: Change


def _git_directory(repository: Path) -> Path:
    root = repository.resolve()
    dot_git = root / ".git"
    if dot_git.exists():
        return dot_git
    if (root / "HEAD").is_file() and (root / "objects").is_dir():
        return root
    raise RevisionError(f"Expected a Git repository root or bare Git directory: {repository}")


def _git(
    directory: Path, *arguments: str, failure: str | None = None, attributes: str | None = None,
) -> bytes:
    environment = git_environment() | {
        "GIT_ALLOW_PROTOCOL": "",
        "GIT_ATTR_NOSYSTEM": "1",
        "GIT_NO_LAZY_FETCH": "1",
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_TERMINAL_PROMPT": "0",
    }
    if attributes is not None:
        environment["GIT_ATTR_SOURCE"] = attributes
    try:
        result = subprocess.run(
            ["git", "--no-optional-locks", "--bare", f"--git-dir={directory}", *arguments],
            cwd=directory if directory.is_dir() else directory.parent,
            env=environment, capture_output=True, timeout=30,
        )
    except OSError as error:
        raise RevisionError(f"Could not read local Git repository: {error}") from error
    except subprocess.TimeoutExpired as error:
        raise RevisionError("Timed out while reading the local Git repository") from error
    if result.returncode:
        details = result.stderr.decode("utf-8", "replace").strip()
        raise RevisionError(failure or f"Git {arguments[0]} failed: {details}")
    return result.stdout


def _resolve(directory: Path, revision: str) -> str:
    failure = f"Unknown revision {revision!r}"
    if not revision or "\0" in revision:
        raise RevisionError(failure)
    commit = _git(
        directory, "rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}",
        failure=failure,
    ).decode("ascii").strip()
    if not re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}", commit):
        raise RevisionError(failure)
    return commit


def resolve_revision(repository: Path, revision: str) -> str:
    """Resolve a commit or commit-ish in the local repository."""
    return _resolve(_git_directory(repository), revision)


def _base_trees(directory: Path, commit: str) -> dict[str, ast.Module]:
    trees = {}
    listing = _git(directory, "ls-tree", "-r", "-z", "--full-tree", commit, "--")
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, kind, object_id = metadata.split()
        if kind != b"blob" or mode not in {b"100644", b"100755"} or not name.endswith(b".py"):
            continue
        file = PurePosixPath(name.decode("utf-8"))
        if any(part.startswith(".") or part == "__pycache__" for part in file.parts):
            continue
        path = file.as_posix()
        source = _git(directory, "cat-file", "blob", object_id.decode("ascii"))
        try:
            trees[path] = ast.parse(source, filename=path)
        except SyntaxError as error:
            raise RevisionError(f"Invalid Python in base revision at {path}: {error.msg}") from error
    return trees


def describe_revision_change(repository: Path, base: str, head: str) -> RevisionChange:
    """Describe base-to-head changes using committed base source and coverage coordinates."""
    directory = _git_directory(repository)
    base_commit, head_commit = _resolve(directory, base), _resolve(directory, head)

    # The reverse patch's destination is the base tree, where stored coverage was collected.
    diff = ("diff", "--no-ext-diff", "--no-textconv", "--no-color", "--no-renames", "--no-relative")
    patch = _git(
        directory, *diff, "--patch", "--unified=3", "--diff-algorithm=myers", "--no-indent-heuristic",
        "--word-diff=none", "--src-prefix=a/", "--dst-prefix=b/", head_commit, base_commit, "--",
        attributes=base_commit,
    )
    changed = _git(
        directory, *diff, "--name-only", "-z", head_commit, base_commit, "--", attributes=base_commit,
    )
    try:
        lines = reverse_changed_lines(patch.decode("utf-8", "surrogateescape"))
        for name in changed.decode("utf-8").split("\0"):
            if name:
                lines.setdefault(name, frozenset())
        trees = _base_trees(directory, base_commit)
    except RevisionError:
        raise
    except ValueError as error:
        raise RevisionError(f"Could not describe the Git diff: {error}") from error
    return RevisionChange(base_commit, head_commit, _describe_change(lines, trees))
