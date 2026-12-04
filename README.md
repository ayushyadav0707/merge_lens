# MergeLens

**A command-line tool for deciding which Python tests to run first after a code change.**

[About](#about-the-project) · [Walkthrough](#walkthrough) · [Run locally](#run-locally) · [Architecture](#architecture) · [Study results](#study-results)

## About the project

When a repository has many tests, picking a few to run while you work can
mean guessing from filenames or waiting for the whole suite. MergeLens uses
evidence from a previous test run. It finds the lines that changed between
two Git commits, checks which pytest tests previously ran those lines, and
puts the tests with the most overlap first. Each result explains its position.

For example, changing refund logic might make `test_cancel_order` your best
first check, even though its name never mentions refunds. You can run the
suggested tests for quick feedback and still run the whole suite to check
for side effects.

The project includes two workflows:

| Workflow | What it does |
| --- | --- |
| **Rank a change** | `prepare` runs pytest in an offline Docker sandbox and saves coverage for the starting commit. `rank` combines that coverage with a Git diff and returns test IDs, scores, and reasons. You can reuse the coverage for more changes based on the same commit. |
| **Evaluate the ranking** | The benchmark uses historical bug fixes and recorded test outcomes to measure how early different rankings surface known failures. It compares coverage ranking with other approaches and exports Markdown and JSON reports. The study includes cases from Black, Poetry, and pandas. |

Coverage comes from the starting commit, so newly added lines have no
coverage history. The benchmark findings and their limits are summarized
in [Study results](#study-results).


<details>
<summary>Open the illustrated diagrams</summary>

[Workflow diagram](docs/readme-assets/workflow.png) · [Example ranking](docs/readme-assets/ranking-example.png) · [Coverage reuse](docs/readme-assets/coverage-reuse.png)

</details>


## What you can try

| Task | What MergeLens gives you |
| --- | --- |
| Run the local demo | An explained test ranking and Markdown and JSON reports from generated toy data |
| Rank a change in your repo | An ordered list of pytest tests using coverage from your base commit |
| Compare another change | A fresh ranking that reuses coverage when the base commit stays the same |
| Inspect the study | Results from Black, Poetry, and pandas, with an offline replay |

## Walkthrough

You changed three lines of refund logic. The test that checks canceled
orders turns out to cover all three.

| Run first | Test | Why it ranks here |
| :---: | --- | --- |
| **1** | `test_cancel_order` | Covered all 3 changed lines |
| 2 | `test_partial_refund` | Covered 1 changed line |
| 3 | `test_update_profile` | Covered 0 changed lines |

Start with `test_cancel_order` for quick feedback. The full suite can still
catch side effects beyond the tests you run first.

## Architecture

~~~text
Base commit → prepare → saved per-test coverage ─┐
                                                 ├── rank → test IDs + reasons
Base + head → Git diff → changed lines ──────────┘
~~~

| Component | Role |
| --- | --- |
| Coverage collection | Runs pytest on the base commit in an offline Docker sandbox |
| Change analysis | Compares the two commits to find changed lines |
| Test ranking | Counts how many changed lines each test covered and breaks ties by test ID |
| Reporting | Exports benchmark metrics and case outcomes in Markdown and JSON |

Preparing coverage runs the base suite. Ranking reads that saved coverage and
can reuse it for several changes against the same base.

## Run locally

The demo uses a small, generated Python project. It prints the test ranking
and writes a Markdown and JSON report.

<details>
<summary><strong>1. Set up the offline environment</strong></summary>

Use Bash on x86-64 Linux or Ubuntu WSL with Git, uv, Python 3.12, and Docker.
The demo uses a trusted local image tagged `mergelens-base:py311`.
See the [image recipe](mergelens/runner/Dockerfile).

The submission ZIP includes the dependency wheels under `source/.uv-cache/`.
For a plain clone, place the supplied `typer-wheelhouse-0.27.0` directory in
the clone's `.uv-cache/`. From the MergeLens checkout, run:

```bash
export PATH="$HOME/.local/bin:$PATH"
export UV_OFFLINE=1 UV_NO_INDEX=1 UV_NO_PYTHON_DOWNLOADS=1
export UV_FIND_LINKS=.uv-cache/typer-wheelhouse-0.27.0
export UV_CACHE_DIR="$PWD/.uv-cache/uv"

(cd "$UV_FIND_LINKS" && sha256sum --check --strict SHA256SUMS) &&
uv sync --offline --locked
```

[Environment guide](docs/environments.md)

</details>

**2. Run the demo**

```bash
bash scripts/demo.sh
```

Open `rank-first.txt` for the ordered tests and `REPORT.md` for the benchmark
summary. The demo prints the output paths. [Example results](docs/TOY-RESULTS.md)

<details>
<summary><strong>Use MergeLens on your own repository</strong></summary>

Set `repo` to the target repository, `base` and `head` to the commits to
compare, and `inputs` to a new directory outside that repository with an
existing parent. From the MergeLens checkout, run:

```bash
uv run --offline --locked mergelens prepare --repo "$repo" --base "$base" \
  --output "$inputs"

uv run --offline --locked mergelens rank --repo "$repo" --base "$base" \
  --head "$head" --stored-data "$inputs" --format json
```

The first command runs pytest in an offline Docker sandbox. Reuse `inputs`
for another change against the same base. Lines and tests added only in the
new commit have no saved base coverage.

If your project needs extra dependencies, build a trusted local image with
those dependencies, pytest-cov, and the MergeLens pytest plugin. Pass its
exact ID with `prepare --image sha256:…`. The base checkout must fit the
sandbox limits and export as a tree of regular files with matching bytes and
modes. For intentionally unparsable, unchanged Python fixtures, see the
[Black CLI example](docs/gate-preparation.md#real-black-cli-and-coverage-reuse).

</details>

## Study results

The primary study setting found zero qualifying failures, so its planned
score was undefined. In a second setting with 51 cases from Black, Poetry,
and pandas, coverage ranking scored **0.952 APFD** under the frozen rule and
**0.943** when ties were averaged in an exploratory analysis. Higher APFD
means failures appear earlier in the ranked list.

The tests or inputs that revealed those failures were edited by the fixes.
Performance on untouched suites remains unmeasured, and the overhead
requirement remains **Partly met**.

[Full results](docs/RESULTS.md) · [Limitations](docs/LIMITATIONS.md) · [Replay the study](docs/study-replay.md)

<details>
<summary><strong>Verification and project docs</strong></summary>

With the offline environment and Docker image ready, run
`bash scripts/verify_all.sh` from a clean checkout. The success line is
`VERIFIED`.

[Independent verification](docs/independent-verification.md) · [Project status](docs/STATUS.md) · [Architecture](docs/MergeLens%20Architecture.md) · [Optional advisory workflow](docs/advisory.md) · [Handoff summary](docs/SUBMISSION.md)

</details>
