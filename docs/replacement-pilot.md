# Licensed P1 replacement pilot

Selected case **Black #1493**, a formatter regression in selecting the
common project root for multiple input paths. The upstream fix and test
are in PR #1518. PyBugHive uses this case as its worked example.
[Issue #1493](https://github.com/psf/black/issues/1493) ·
[Fix and regression test](https://github.com/psf/black/pull/1518/files) ·
[PyBugHive case example](https://pybughive.github.io/details.html)

## Licence and source scope

- Use Black's upstream Git trees as the pilot inputs. Both pinned revisions
  carry the same MIT `LICENSE` with SHA-256
  `9c0428f0c3b4779850cf5bd96e11aaa8afc72d4a86d4a36223d7aba2e58d6e00`.
  Both trees also carry the same `src/blib2to3/LICENSE` with SHA-256
  `5789881b8aeb9c91f5835f5bb7cabe84a0fecd4bb2be2f54c9e6957a78ec799d`.
  Retain the applicable copyright and licence notices with any distributed
  upstream code. [Upstream licence](https://github.com/psf/black/blob/main/LICENSE)
- PyBugHive's offline dump v1.0.0 part 1 has DOI
  `10.5281/zenodo.8339477` and an explicit CC BY 4.0 grant. It lists a
  Black archive. Use the upstream commits for this pilot and credit the
  PyBugHive example as the case discovery source. Keep attribution and
  a change notice with any later reuse of material from the deposit.
  [Versioned deposit](https://zenodo.org/records/8339477#rights) ·
  [CC BY 4.0 terms](https://creativecommons.org/licenses/by/4.0/legalcode)
- Approved acquisition for **pilot preparation** is the public
  `https://github.com/psf/black.git` Git endpoint for the exact fix and
  its first parent. Stage those objects under `.pytest_cache/` and
  inspect Git metadata. Dependency sources will be recorded when the
  case requirements are known.

## Case pins and settings

| Item | Value |
| --- | --- |
| Project and case | `psf/black` issue `1493` |
| Fixed Git commit | `2471b9256d9d9dfea1124d20072201693b9b0865` |
| Buggy Git commit | `f90f50a7436ca13517933c290ef007e7cb2e7258`, verified first parent |
| Production patch path | `src/black/__init__.py` |
| Source-only patch SHA-256 | `7aa95321c7f5834d6185f53055a15c2ab4593c9da28a97bfa62a3eb040b5f3b9` |
| Regression test | `tests/test_black.py::BlackTestCase::test_find_project_root` |
| Environment | The pinned CI workflow includes Python 3.8 and runs `coverage run -m unittest`. Use the existing Python 3.8.3 harness as the candidate. The exact dependencies and pytest collection need verification. |

[Fixed tree](https://github.com/psf/black/tree/2471b9256d9d9dfea1124d20072201693b9b0865) ·
[Buggy tree](https://github.com/psf/black/tree/f90f50a7436ca13517933c290ef007e7cb2e7258) ·
[Pinned CI workflow](https://github.com/psf/black/blob/2471b9256d9d9dfea1124d20072201693b9b0865/.github/workflows/test.yml)

The upstream PR adds the regression test to an existing test module.
For Setting B, retain the fixed module when reversing the source patch.
Setting A eligibility is determined by comparing test modules to the
actual buggy revision. The added test cannot qualify for Setting A.
The run will measure positive labels in both settings independently.
[Source and test changes](https://github.com/psf/black/pull/1518/files)

## Local preparation evidence

The ignored directory `.pytest_cache/replacement-black-1493-f8xhdbtx/`
contains the Git store `objects/`, pinned `fixed/` and `buggy/` trees,
`source-fix.patch`, and provenance receipts. Both trees passed snapshot
verification with 149 files each. The source-only patch applied in
reverse and matched the pinned buggy tree with the sole permitted
fixed copy of `tests/test_black.py`. The test module belongs in both
`required_test_files` and `preserve_test_files`.

Static analysis identified `find_project_root` after excluding these
raw formatter fixtures through the explicit `analysis_fixtures` input.
The files have identical tracked contents and modes at both pins and
remain in the staged snapshots and test checkout.

- `tests/data/async_as_identifier.py`
- `tests/data/numeric_literals_py2.py`
- `tests/data/python2.py`
- `tests/data/python2_unicode_literals.py`

`candidate.json` records commits, licences, test identity and patch
hash. `preparation.json` records the tree counts, reverse-patch check,
historical package requirements, and original parser failure.
`static-analysis.json` records the successful analysis. This was static
preparation. Live reproduction, regression collection and per-setting
labels remain pending along with a pinned offline case environment.

## Environment preparation

The pinned CI installs `.[d]`, including the BlackD test dependencies.
Resolve those dependencies for Python 3.8.3 and replay the verified
wheel lock before assembling the case image.

Black imports `_black_version`, which the upstream build generates via
setuptools-scm. The Git snapshot lacks that generated file. Record how
the offline build supplies it and verify within the sandbox that Black
loads from `/repo/src`, so the fixed and reversed runs exercise their
respective source trees. The same smoke check should confirm that pytest
collects the exact expected regression node.
[Pinned packaging configuration](https://github.com/psf/black/blob/2471b9256d9d9dfea1124d20072201693b9b0865/setup.py) ·
[Offline dependency workflow](environments.md#offline-case-dependency-locks)

## Gate potential

The current PyBugHive catalogue lists 38 Black and 11 Poetry issues.
The CC BY 4.0 v1.0.0 part 1 deposit lists both archives. Treat Black
and Poetry as candidates for the later gate. Check the counts in that
exact licensed version and pin the ordered inventory before using it
for a gate sample. The catalogue counts are candidate counts. The
reproduction, Setting A yield and accepted-count thresholds remain
experimental outcomes. The third project remains a later decision.
[Project catalogue](https://pybughive.github.io/details.html) ·
[Pinned deposit file list](https://zenodo.org/records/8339477)
