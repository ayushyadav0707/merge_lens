"""Generation and labeling of synthetic benchmark cases."""

import ast
import io
import tokenize
from collections.abc import Mapping, Set
from dataclasses import dataclass
from itertools import islice, zip_longest
from random import Random


@dataclass(frozen=True)
class BranchMutant:
    module: str
    line: int
    content: bytes
    data: str = "SYNTHETIC"


def _covered_branches(module: str, content: bytes, covered: Set[int]) -> list[BranchMutant]:
    encoding, _ = tokenize.detect_encoding(io.BytesIO(content).readline)
    source = content.decode(encoding).encode("utf-8")
    lines = source.splitlines(keepends=True)
    offsets = [0]
    for line in lines:
        offsets.append(offsets[-1] + len(line))
    conditions = [node.test for node in ast.walk(ast.parse(content, filename=module))
                  if isinstance(node, (ast.If, ast.IfExp)) and node.test.lineno in covered]
    mutants = {}
    for condition in sorted(conditions, key=lambda value: (value.lineno, value.col_offset)):
        if condition.lineno in mutants:
            continue
        start = offsets[condition.lineno - 1] + condition.col_offset
        end = offsets[condition.end_lineno - 1] + condition.end_col_offset
        revised = source[:start] + b"not (" + source[start:end] + b")" + source[end:]
        revised = revised.decode("utf-8").encode(encoding)
        ast.parse(revised, filename=module)
        mutants[condition.lineno] = BranchMutant(module, condition.lineno, revised)
    return list(mutants.values())


def select_branch_mutants(sources: Mapping[str, bytes], coverage: Mapping[str, Set[int]], *,
                          seed: int, limit: int) -> tuple[BranchMutant, ...]:
    """Select unique covered branches in a seeded round robin over modules."""
    if type(limit) is not int or limit < 1:
        raise ValueError("The mutation limit must be positive")
    rng = Random(seed)
    modules = sorted(sources.keys() & coverage.keys())
    rng.shuffle(modules)
    candidates = []
    for module in modules:
        rows = _covered_branches(module, sources[module], coverage[module])
        rng.shuffle(rows)
        if rows:
            candidates.append(rows)
    result = (row for group in zip_longest(*candidates) for row in group if row is not None)
    return tuple(islice(result, limit))
