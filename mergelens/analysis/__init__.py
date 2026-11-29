"""Describe changed fixed-side lines, symbols and imports for a toy reverse patch."""

import ast
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

_HUNK = re.compile(r"^@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


@dataclass(frozen=True)
class Change:
    lines: dict[str, frozenset[int]]
    symbols: dict[str, frozenset[str]]
    imports: dict[str, frozenset[str]]


def _diff_path(header: str, prefix: str) -> str | None:
    path = header.split("\t", 1)[0]
    if path == "/dev/null":
        return None
    file = PurePosixPath(path.removeprefix(prefix))
    if not path.startswith(prefix) or file.is_absolute() or ".." in file.parts or not file.parts:
        raise ValueError(f"unsupported Git patch path: {path!r}")
    return file.as_posix()


def reverse_changed_lines(fix_patch: str) -> dict[str, frozenset[int]]:
    """Read fix additions as reverse removals, using coordinates on the fixed tree."""
    changed: dict[str, set[int]] = {}
    old = None
    file = None
    before = after = position = end = 0
    deleting = False
    added = False

    def finish_block() -> None:
        nonlocal deleting, added
        if deleting and not added and file is not None and end > 0:
            changed[file].add(min(max(position, 1), end))
        deleting = added = False

    for line in fix_patch.splitlines():
        if before or after:
            if line.startswith("\\ No newline"):
                continue
            marker = line[:1]
            if marker == " ":
                finish_block()
                before -= 1
                after -= 1
                position += 1
            elif marker == "-":
                before -= 1
                deleting = True
            elif marker == "+":
                if file is not None:
                    changed[file].add(position)
                after -= 1
                position += 1
                added = True
            else:
                raise ValueError("malformed Git patch hunk")
            if before < 0 or after < 0:
                raise ValueError("mismatched Git patch hunk lengths")
            if before == after == 0:
                finish_block()
        elif line.startswith("--- "):
            old = _diff_path(line[4:], "a/")
        elif line.startswith("+++ "):
            new = _diff_path(line[4:], "b/")
            file = new
            name = new or old
            if name is None:
                raise ValueError("missing Git patch path")
            changed.setdefault(name, set())
        elif line.startswith("@@"):
            match = _HUNK.match(line)
            if not match:
                raise ValueError("malformed Git patch hunk header")
            before = int(match[1] or 1)
            position = int(match[2])
            after = int(match[3] or 1)
            end = position + after - 1
        elif line.startswith(("Binary files ", "GIT binary patch", "rename from ", "rename to ")):
            raise ValueError("binary or rename-only changes are outside the toy patch format")
    if before or after:
        raise ValueError("truncated Git patch hunk")
    return {path: frozenset(lines) for path, lines in changed.items()}


class _Symbols(ast.NodeVisitor):
    def __init__(self) -> None:
        self.scope: list[str] = []
        self.spans: list[tuple[int, int, str]] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self.scope.append(node.name)
        start = min([node.lineno, *(decorator.lineno for decorator in node.decorator_list)])
        self.spans.append((start, node.end_lineno or node.lineno, ".".join(self.scope)))
        self.generic_visit(node)
        self.scope.pop()

    visit_AsyncFunctionDef = visit_FunctionDef


def _python_trees(root: Path, ignored_fixtures: frozenset[str] = frozenset()) -> dict[str, ast.Module]:
    trees = {}
    for file in sorted(root.rglob("*.py")):
        path = file.relative_to(root)
        name = path.as_posix()
        if name in ignored_fixtures or any(part.startswith(".") or part == "__pycache__" for part in path.parts):
            continue
        trees[name] = ast.parse(file.read_bytes(), filename=name)
    return trees


def import_links(root: Path) -> dict[str, frozenset[str]]:
    return _import_links(_python_trees(root))


def _import_links(trees: dict[str, ast.Module]) -> dict[str, frozenset[str]]:
    modules = {}
    for path in trees:
        parts = PurePosixPath(path).with_suffix("").parts
        names = parts[:-1] if parts[-1] == "__init__" else parts
        if names:
            modules[".".join(names)] = path
    links = {}
    for path, tree in trees.items():
        package = PurePosixPath(path).parts[:-1]
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.update(alias.name for alias in node.names)
            if isinstance(node, ast.ImportFrom):
                if node.level > len(package):
                    continue
                prefix = package[:len(package) - node.level + 1] if node.level else ()
                base = ".".join((*prefix, *([node.module] if node.module else [])))
                if base:
                    imports.add(base)
                    imports.update(f"{base}.{alias.name}" for alias in node.names)
        dependencies = set()
        for name in imports:
            parts = name.split(".")
            for count in range(1, len(parts) + 1):
                prefix = ".".join(parts[:count])
                if prefix in modules:
                    dependencies.add(modules[prefix])
        links[path] = frozenset(dependencies - {path})
    return links


def describe_reverse_change(fixed: Path, fix_patch: str, *, ignored_fixtures: Iterable[str] = ()) -> Change:
    """Parse the fixed tree with optional exclusions for named syntax fixtures."""
    lines = reverse_changed_lines(fix_patch)
    fixtures = frozenset(ignored_fixtures)
    changed_fixtures = lines.keys() & fixtures
    if changed_fixtures:
        raise ValueError(f"Cannot ignore a changed file: {min(changed_fixtures)!r}")
    return _describe_change(lines, _python_trees(fixed, fixtures))


def _describe_change(lines: dict[str, frozenset[int]], trees: dict[str, ast.Module]) -> Change:
    symbols = {}
    for path, changed in lines.items():
        visitor = _Symbols()
        if path in trees:
            visitor.visit(trees[path])
        spans = sorted(visitor.spans, key=lambda span: (span[1] - span[0], -span[0], span[2]))
        matched = set()
        for line in changed:
            for first, last, name in spans:
                if first <= line <= last:
                    matched.add(name)
                    break
        symbols[path] = frozenset(matched)
    return Change(lines, symbols, _import_links(trees))
