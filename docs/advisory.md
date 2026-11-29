# Offline advisory workflow

The Change Analyst reads the specified Git diff and the saved fixed-state ranking inputs. It returns the existing coverage ranking and a predefined review note. The Test Verifier can run one explicit selection of up to 20 ranked pytest node IDs against a local snapshot that matches the pinned head commit. It uses the existing Docker sandbox and returns each observed test outcome.

The two-node LangGraph runs once per invocation. The default adapter uses a deterministic rule to select a predefined note. The graph disables tracing. Adapter output passes through a note allowlist before the graph can continue. The tool set consists of the existing read-only ranker and one optional sandboxed pytest call. The report always identifies itself as advisory and retains the original order. [LangGraph StateGraph reference](https://reference.langchain.com/python/langgraph/graph/state/StateGraph)

Use CPython 3.12 on Linux x86-64. Extract the advisory dependency archive and set `wheelhouse` to its `wheels` directory. From the MergeLens checkout, install the pinned wheels into a separate environment.

```bash
uv venv --offline --python 3.12 "$advisory_env"
uv pip install --offline --no-index --only-binary :all: --require-hashes \
  --python "$advisory_env/bin/python" --find-links "$wheelhouse" \
  --requirements docs/environment-locks/advisory-linux-cp312.lock
```

Run the Change Analyst with the same repository, revisions and stored-data inputs used by the rank command.

```bash
"$advisory_env/bin/python" -B -m mergelens.agents \
  --repo "$repo" --base "$base" --head "$head" --stored-data "$case_archive"
```

Add the following options to request the Test Verifier. Repeat `--verify-test` for each selected node ID. The snapshot must be a separate export of the exact head revision and the image must already be present locally. Repeat `--analysis-fixture` when the diff includes unchanged legacy grammar fixtures that the ranker needs to recognize.

```bash
"$advisory_env/bin/python" -B -m mergelens.agents \
  --repo "$repo" --base "$base" --head "$head" --stored-data "$case_archive" \
  --verify-checkout "$head_snapshot" --verify-image "$image_id" --verify-test "$node_id"
```

Run the focused workflow tests from the locked project environment with the advisory environment on `PYTHONPATH`.

```bash
advisory_site=$("$advisory_env/bin/python" -c 'import sysconfig; print(sysconfig.get_path("purelib"))')
PYTHONPATH="$PWD:$advisory_site" .venv/bin/python -B -m pytest -q -m advisory tests/test_advisory.py
```
