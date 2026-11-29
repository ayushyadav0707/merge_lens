from pathlib import Path

import pytest

from mergelens.analysis import describe_reverse_change, import_links, reverse_changed_lines


FIXTURE = Path(__file__).parent / "fixtures" / "toy"


def test_reverse_patch_maps_fixed_lines_to_functions():
    change = describe_reverse_change(FIXTURE, (FIXTURE / "add-tax.fix.patch").read_text())
    assert change.lines == {"toy_math.py": frozenset({2})}
    assert change.symbols == {"toy_math.py": frozenset({"add_tax"})}
    assert change.imports["test_toy_math.py"] == frozenset({"toy_math.py"})


def test_hunk_coordinates_and_deletion_only_anchor():
    diff = """diff --git a/src.py b/src.py
--- a/src.py
+++ b/src.py
@@ -6,4 +6,5 @@
 a
-b
+c
+d
 e
 f
@@ -15,3 +16,2 @@
 m
-n
 o
"""
    assert reverse_changed_lines(diff) == {"src.py": frozenset({7, 8, 17})}


def test_imports_resolve_packages_and_ignore_external_dependencies(tmp_path):
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("")
    (pkg / "math.py").write_text("def add():\n    pass\n")
    (pkg / "service.py").write_text("from . import math\nimport third_party\n")
    (tmp_path / "test_service.py").write_text("import pkg.service\n")
    links = import_links(tmp_path)
    assert links["pkg/service.py"] == frozenset({"pkg/__init__.py", "pkg/math.py"})
    assert links["test_service.py"] == frozenset({"pkg/__init__.py", "pkg/service.py"})


def test_deleted_file_is_changed_even_without_fixed_lines():
    diff = """diff --git a/obsolete.py b/obsolete.py
deleted file mode 100644
--- a/obsolete.py
+++ /dev/null
@@ -1 +0,0 @@
-def old(): pass
"""
    assert reverse_changed_lines(diff) == {"obsolete.py": frozenset()}


def test_reverse_analysis_can_exclude_a_named_unchanged_syntax_fixture(tmp_path):
    (tmp_path / "source.py").write_text("def answer():\n    return 2\n")
    (tmp_path / "test_source.py").write_text("from source import answer\n")
    fixture = tmp_path / "fixtures"
    fixture.mkdir()
    (fixture / "python2.py").write_text("print 'old grammar'\n")
    patch = "--- a/source.py\n+++ b/source.py\n@@ -2 +2 @@\n-    return 1\n+    return 2\n"

    with pytest.raises(SyntaxError):
        describe_reverse_change(tmp_path, patch)
    change = describe_reverse_change(tmp_path, patch, ignored_fixtures=("fixtures/python2.py",))
    assert change.symbols["source.py"] == frozenset({"answer"})
    assert change.imports["test_source.py"] == frozenset({"source.py"})
    assert (fixture / "python2.py").read_text() == "print 'old grammar'\n"


def test_reverse_analysis_rejects_excluding_a_changed_file(tmp_path):
    (tmp_path / "source.py").write_text("value = 2\n")
    patch = "--- a/source.py\n+++ b/source.py\n@@ -1 +1 @@\n-value = 1\n+value = 2\n"
    with pytest.raises(ValueError, match="changed file"):
        describe_reverse_change(tmp_path, patch, ignored_fixtures=("source.py",))
