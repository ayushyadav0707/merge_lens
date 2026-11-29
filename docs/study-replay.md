# Replay the MergeLens study

The local study archive includes the finalized real-case archives, the execution and queue ledgers, the synthetic feature and label receipts, and a hash-locked Linux x86-64 analysis wheelhouse. Each real case includes its upstream commit pins, reverse patch, dependency lock and runtime image ID. See the results report for the study endpoint and test scope.

From a clean source checkout of the study release, set `evidence` to the absolute path to the extracted study evidence directory. Use an installed CPython 3.12 and `uv` to create a fresh analysis environment from the bundled wheels.

```bash
cd "$evidence"
sha256sum --check --quiet SHA256SUMS
uv venv --offline --python 3.12 "$analysis_env"
uv pip install --offline --no-index --only-binary :all: --require-hashes \
  --python "$analysis_env/bin/python" --find-links analysis/wheels \
  --requirements analysis/requirements.lock
```

Replay the baseline metrics, freeze and verify the held-out memberships, fit the models, and score the saved orders from the clean source checkout.

```bash
bash scripts/replay_study.sh "$evidence" "$fresh_replay_dir" "$analysis_env/bin/python"
```

The replay checks that the baseline JSON matches byte for byte and that the learned rankings and scores match the study release. The evaluation also writes a fresh membership file bound to the extracted evidence paths.

To reexecute a historical case, stage the exact fixed and parent snapshots, image and dependency lock listed under that run's `environment/` directory. Set the input paths in a separate copy of its configuration to the staged files. Run the case from a clean MergeLens source checkout with a fresh ID and output paths.

```bash
python -B -m scripts.run_benchmark_case --config "$staged_config" \
  --run-id "$fresh_run_id" --output "$case_archive" --report "$case_report"
```

Historical checkout execution requires the pinned Docker images and upstream sources. The portable metrics replay uses the archived observations and runs without Docker. [Case staging and timing](post-gate-benchmark.md) · [Environment assembly](environments.md)
