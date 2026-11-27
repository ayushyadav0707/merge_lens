# Prototype blockers

| Check | Observed result | Impact |
| --- | --- | --- |
| Docker on 27 November 2026 | `docker run --rm hello-world` was unavailable in PowerShell. The same command via Ubuntu returned `Wsl/E_ACCESSDENIED` before Docker started. | The live sandbox suite, image build, and Docker toy run are blocked from this session. |
| Package network and uv on 27 November 2026 | PyPI DNS resolution failed. PowerShell could not invoke `uv add --offline numpy scipy`, and the Ubuntu executable is inaccessible through the WSL invocation. | The uv dependency and lockfile update is pending. |
| Git writes on 27 November 2026 | Git can read the workspace when given its git directory and worktree explicitly, but staging the first test fails to create .git/index.lock (permission denied). | The required test-first and implementation commits cannot be written in this session. |
| Ubuntu Python on 27 November 2026 | Both Ubuntu invocations failed at WSL startup. Bundled Windows Python 3.12 can run portable tests against the existing cached pytest modules. | POSIX manifest and lock tests still require Ubuntu. |
| Bash wrapper | Git Bash failed during startup with NtCreateDirectoryObject and 0xC0000022. Ubuntu execution already fails with Wsl/E_ACCESSDENIED. | The verifier's Python body can run under bundled Windows Python. The Bash entry point still needs a live Ubuntu run. |
| Verifier host runtime | Bundled Windows Python ran the portable tests. The cached Linux Hypothesis package cannot load hypothesis._native on Windows, and Windows Python lacks fcntl. | The accepted manifest suite and duplicate-ID mutation need a full Ubuntu rerun. |
| Phase 2 prerequisites on 27 November 2026 | Typer is absent from pyproject.toml and uv.lock. The WSL launch returned Wsl/E_ACCESSDENIED, and staging TASK2.md failed at .git/index.lock. | The CLI requires the locked Typer dependency from the user's WSL setup. The native verifier and commits require a writable WSL session. |
