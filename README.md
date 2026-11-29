# MergeLens

MergeLens ranks Python tests for a Git change using stored fixed-revision
data. It explains the ordering and exports Markdown and JSON benchmark
reports. Rankings are advisory. The rank command reads stored data, and
the benchmark runs the suite to collect outcomes. The verified prototype
exercises that workflow on generated **TOY DATA**. One accepted Black
pilot reproduced a real regression. Multi-project evaluation remains
open. [Submission summary](docs/SUBMISSION.md)

## 1. Check the prerequisites

Use Bash and Git on x86-64 Linux or Ubuntu WSL, with uv and a locally
available Python 3.12 interpreter. Live tests and the demo need a local
Docker daemon and a trusted local image tagged `mergelens-base:py311`.
Provision that image before the offline session. The demo and verifier use
the existing image through the sandbox runner. [Image recipe](mergelens/runner/Dockerfile)

## 2. Install offline from the repository root

The lockfile references the Git-ignored directory
`.uv-cache/typer-wheelhouse-0.27.0/`. The submission ZIP includes that
wheelhouse at the expected path under `source/`. A plain clone needs the
wheels and build backend supplied alongside the repository. For a clone on the
original WSL machine, copy the wheelhouse as follows.

```bash
mkdir -p .uv-cache
cp -a /home/ayush_yadav/mergelens/.uv-cache/typer-wheelhouse-0.27.0 .uv-cache/
```

On another machine, put the supplied directory at the same
repository-relative path. Run the next block in the original checkout or
the prepared clone.

```bash
export PATH="$HOME/.local/bin:$PATH"
export UV_OFFLINE=1 UV_NO_INDEX=1 UV_NO_PYTHON_DOWNLOADS=1
export UV_FIND_LINKS=.uv-cache/typer-wheelhouse-0.27.0
export UV_CACHE_DIR="$PWD/.uv-cache/uv"

(cd "$UV_FIND_LINKS" && sha256sum --check --strict SHA256SUMS) &&
uv sync --offline --locked
```

## 3. Run the checks and demo

```bash
mkdir -p .pytest_cache
uv run --offline --locked python -B -m pytest -q --basetemp .pytest_cache/default-tests
uv run --offline --locked python -B -m pytest -q -m sandbox --basetemp .pytest_cache/sandbox-tests
bash scripts/verify_all.sh
bash scripts/demo.sh
```

The full verifier requires a clean Git worktree and checks both suites,
registered mutations, and container cleanup. Its success line is `VERIFIED`.
The demo generates a fresh toy benchmark, ranks one case twice, compares
the rankings, and exports both report formats. It prints the output paths.

To rank a local pytest repository, pass the coverage-bearing base
revision and a saved case directory containing fixed-state coverage,
test history, and their provenance file.

```bash
uv run --offline --locked mergelens rank --repo "$repo" --base "$base" \
  --head "$head" --stored-data "$case_archive" --format json
```

For intentionally unparsable Python grammar samples, repeat
`--analysis-fixture` with each repository-relative path. MergeLens
checks that each named fixture is tracked and unchanged at both
revisions before omitting it from AST analysis. The stored tests remain
in the ranking. [Black CLI checks](docs/gate-preparation.md#real-black-cli-and-coverage-reuse)

## 4. Read the output

- `rank-first.txt` and `rank-second.txt` show commits, ordered tests, and
  ranking reasons. An empty `rank.diff` means the outputs match.
- `REPORT.md` and `report.json` show the source run, settings, commits,
  ranker metrics, intervals, and exclusions. Setting A uses stable,
  unchanged tests. Setting B uses all stable tests. Recall@K, recall at
  time budget, time to first failure, and missed-failure rate are
  **PROVISIONAL**.
- `cases.jsonl` records reverse-patch results and reasons for exclusions.
  `results.csv` contains case-level scores.

The fixtures give coverage ranking a built-in advantage. The measured
scores describe those fixtures. [TOY DATA results](docs/TOY-RESULTS.md) ·
[Limitations](docs/LIMITATIONS.md) · [Verification status](docs/STATUS.md)

## Study results and replay

The post-gate study evaluated 51 accepted cases across Black, Poetry,
and pandas under the frozen Setting B plan. The results report covers
the baseline comparisons, the mutation-trained logistic ranker and
the project-specific test scopes. The study package replays both
analyses offline. [Study results](docs/RESULTS.md) · [Replay instructions](docs/study-replay.md)

The optional offline advisory workflow explains the saved ranking and
verifies explicitly selected tests through the sandbox. [Advisory workflow](docs/advisory.md)
