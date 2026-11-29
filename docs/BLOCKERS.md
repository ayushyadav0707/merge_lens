# Prototype blockers

## P1 real-case prerequisites

On 29 November 2026, MASTER-FULL.md authorized agent approval of the
working brief and pinned inventory. P0 built and smoke-tested the
Python 3.8.3 interpreter base. The legacy harness passes its synthetic
runtime check. The replacement pilot uses the MIT-licensed upstream
Black #1493 commit pair. The source-only reverse patch and static
analysis passed. Remaining prerequisites are a Black dependency artifact
lock, a local case image, and verified pytest collection.
[Replacement pilot](replacement-pilot.md)

BugsInPy terms remain unresolved for any future use. The earlier FastAPI
and Starlette pins also conflict, and the target platform lacks matching
wheels for 11 requests.
[Earlier FastAPI environment evidence](environments.md#fastapi-bug-4-dependency-availability) · [Owner actions](owner-actions.md)

## Real-case delivery outcome

FastAPI bug 4 was skipped before setup on 29 November 2026 during
prototype delivery. At that checkpoint the substitute brief was
**DRAFT** and the licence was **unverified**. No case was attempted,
so there is no exclusion row, build timing, or real-case measurement.
[Working brief](substitute-brief.md) · [Licence evidence](case-inventory.md#licence-review)

## Earlier environment blockers

| Check | Observed result | Impact |
| --- | --- | --- |
| Docker on 27 November 2026 | `docker run --rm hello-world` was unavailable in PowerShell. The same command via Ubuntu returned `Wsl/E_ACCESSDENIED` before Docker started. | The live sandbox suite, image build, and Docker toy run are blocked from this session. |
| Package network and uv on 27 November 2026 | PyPI DNS resolution failed. PowerShell could not invoke `uv add --offline numpy scipy`, and the Ubuntu executable is inaccessible through the WSL invocation. | The uv dependency and lockfile update is pending. |
| Git writes on 27 November 2026 | Git can read the workspace when given its git directory and worktree explicitly, but staging the first test fails to create .git/index.lock (permission denied). | The required test-first and implementation commits cannot be written in this session. |
| Ubuntu Python on 27 November 2026 | Both Ubuntu invocations failed at WSL startup. Bundled Windows Python 3.12 can run portable tests against the existing cached pytest modules. | POSIX manifest and lock tests still require Ubuntu. |
| Bash wrapper | Git Bash failed during startup with NtCreateDirectoryObject and 0xC0000022. Ubuntu execution already fails with Wsl/E_ACCESSDENIED. | The verifier's Python body can run under bundled Windows Python. The Bash entry point still needs a live Ubuntu run. |
| Verifier host runtime | Bundled Windows Python ran the portable tests. The cached Linux Hypothesis package cannot load hypothesis._native on Windows, and Windows Python lacks fcntl. | The accepted manifest suite and duplicate-ID mutation need a full Ubuntu rerun. |
| Earlier CLI prerequisite on 27 November 2026 | Typer was missing from the project dependencies, lockfile, and local package caches. | The offline WSL verifier skipped both CLI smoke tests. |

The startup and staging blockers above describe the restricted Windows shell
attempts. Approved Ubuntu execution with `~/.local/bin` on PATH supported the
Phase 2 verifier and Phase 3 preflight.

## Resolved Typer blocker

Commit `2c78716` pins Typer 0.27.0. Offline setup requires the local wheelhouse
at `.uv-cache/typer-wheelhouse-0.27.0/` relative to the repository root. Git
ignores that directory. A fresh WSL environment with an empty uv cache
installed the locked dependencies from the wheelhouse. [Lockfile](../uv.lock)

Both CLI smoke tests passed. The full WSL run ended in `VERIFIED` with 271
default tests, four live Docker tests, 61 mutation checks, zero skips, a
clean worktree, and no leftover MergeLens containers.
