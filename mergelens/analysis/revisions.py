"""Read a local Git diff using the line coordinates of committed base coverage."""

import ast
import hashlib
import os
import re
import stat
import subprocess
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from mergelens.analysis import Change, _describe_change, reverse_changed_lines
from mergelens.bench.reproduce import git_environment


class RevisionError(ValueError):
    """A local repository or revision could not be verified or analyzed."""


@dataclass(frozen=True)
class RevisionChange:
    base_commit: str
    head_commit: str
    change: Change


type RevisionFiles = dict[str, tuple[bool | None, str]]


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


def _tree_entries(directory: Path, commit: str):
    listing = _git(directory, "ls-tree", "-r", "-z", "--full-tree", commit, "--")
    for entry in listing.split(b"\0"):
        if entry:
            metadata, name = entry.split(b"\t", 1)
            mode, kind, object_id = metadata.split()
            yield mode, kind, object_id, name


def revision_files(
    repository: Path, commit: str, *, allowed_symlinks: frozenset[str] = frozenset(),
) -> RevisionFiles:
    """Read regular files and any explicitly allowed link blobs at a pinned commit."""
    directory = _git_directory(repository)
    if _resolve(directory, commit) != commit:
        raise RevisionError("Snapshot verification requires an exact commit ID")
    files = {}
    for mode, kind, object_id, name in _tree_entries(directory, commit):
        path = os.fsdecode(name)
        if kind == b"blob" and mode == b"120000" and path in allowed_symlinks:
            files[path] = (None, object_id.decode("ascii"))
            continue
        if kind != b"blob" or mode not in {b"100644", b"100755"}:
            raise RevisionError(f"Unsupported Git tree entry {path!r}")
        files[path] = (mode == b"100755", object_id.decode("ascii"))
    return files


def verify_snapshot(
    snapshot: Path, files: RevisionFiles, *, alternates: RevisionFiles | None = None,
) -> list[str]:
    """Check snapshot bytes and modes and return any permitted alternate paths used."""
    if snapshot.is_symlink() or not snapshot.is_dir():
        raise RevisionError(f"Expected a snapshot directory: {snapshot}")
    snapshot = snapshot.resolve()
    alternates = alternates or {}
    directories = {
        parent.as_posix() for name in files.keys() | alternates.keys() for parent in PurePosixPath(name).parents
    }
    seen, preserved = set(), []
    pending = [snapshot]
    while pending:
        for path in pending.pop().iterdir():
            name = path.relative_to(snapshot).as_posix()
            mode = path.lstat().st_mode
            if stat.S_ISDIR(mode) and name in directories:
                pending.append(path)
                continue
            expected = files.get(name)
            alternate = alternates.get(name)
            target = expected or alternate
            if target is None:
                raise RevisionError(f"Unexpected snapshot entry {name!r}")
            digest = hashlib.sha1() if len(target[1]) == 40 else hashlib.sha256()
            if stat.S_ISLNK(mode) and target[0] is None:
                link_target = os.readlink(path)
                link = Path(link_target)
                try:
                    stays_inside = (
                        not link.is_absolute()
                        and Path(os.path.normpath(path.parent / link)).is_relative_to(snapshot)
                        and path.resolve().is_relative_to(snapshot)
                    )
                except (OSError, RuntimeError):
                    stays_inside = False
                if not stays_inside:
                    raise RevisionError(f"Symbolic link must resolve inside the snapshot: {name!r}")
                link_bytes = os.fsencode(link_target)
                digest.update(f"blob {len(link_bytes)}\0".encode("ascii"))
                digest.update(link_bytes)
                observed = (None, digest.hexdigest())
            elif stat.S_ISREG(mode) and target[0] is not None:
                with path.open("rb") as source:
                    size = os.fstat(source.fileno()).st_size
                    digest.update(f"blob {size}\0".encode("ascii"))
                    hashlib.file_digest(source, lambda: digest)
                observed = (bool(mode & stat.S_IXUSR), digest.hexdigest())
            else:
                raise RevisionError(f"Unexpected snapshot entry {name!r}")
            if observed != expected:
                if observed != alternate:
                    raise RevisionError(f"Snapshot entry differs from the pinned revision: {name!r}")
                preserved.append(name)
            seen.add(name)
    missing = files.keys() - seen
    if missing:
        raise RevisionError(f"Snapshot is missing tracked file {min(missing)!r}")
    return sorted(preserved)


def validate_analysis_fixtures(
    fixtures: frozenset[str], base_files: RevisionFiles, head_files: RevisionFiles,
) -> None:
    for path in sorted(fixtures):
        if not path.endswith(".py") or path not in base_files or base_files[path] != head_files.get(path):
            raise RevisionError(f"Analysis fixture must be tracked and unchanged at both revisions: {path!r}")


def _base_trees(directory: Path, commit: str, fixtures: frozenset[str]) -> dict[str, ast.Module]:
    trees = {}
    for mode, kind, object_id, name in _tree_entries(directory, commit):
        if kind != b"blob" or mode not in {b"100644", b"100755"} or not name.endswith(b".py"):
            continue
        file = PurePosixPath(name.decode("utf-8"))
        if any(part.startswith(".") or part == "__pycache__" for part in file.parts):
            continue
        path = file.as_posix()
        if path in fixtures:
            continue
        source = _git(directory, "cat-file", "blob", object_id.decode("ascii"))
        try:
            trees[path] = ast.parse(source, filename=path)
        except SyntaxError as error:
            raise RevisionError(f"Invalid Python in base revision at {path}: {error.msg}") from error
    return trees


def describe_revision_change(
    repository: Path, base: str, head: str, *, analysis_fixtures: tuple[str, ...] = (),
) -> RevisionChange:
    """Describe base-to-head changes using committed base source and coverage coordinates."""
    directory = _git_directory(repository)
    base_commit, head_commit = _resolve(directory, base), _resolve(directory, head)
    fixtures = frozenset(analysis_fixtures)
    if fixtures:
        validate_analysis_fixtures(
            fixtures, revision_files(repository, base_commit), revision_files(repository, head_commit),
        )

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
        trees = _base_trees(directory, base_commit, fixtures)
    except RevisionError:
        raise
    except ValueError as error:
        raise RevisionError(f"Could not describe the Git diff: {error}") from error
    return RevisionChange(base_commit, head_commit, _describe_change(lines, trees))
