# MergeLens

## Benchmark manifest

`mergelens.bench.manifest` defines `CaseRecord` and provides `append_case(path, case)`
and `read_manifest(path)`. The manifest stores one validated case per JSONL line in
TDD field order. Reads and appends reject repeated JSON keys and duplicate
case IDs already in the manifest, with the offending line number. Appends
also reject a new record whose case ID is already present.

Every record has all 16 keys. Accepted cases require `reverse_patch_applies`
to be true and `exclusion_reason` to be null.
Excluded cases require an approved reason and may have null environment and
reproduction values.

Run the tests from the repository root with Python 3.12 and uv.

```sh
uv run pytest
```

## Toy prototype

Build the offline runtime image from an authorized Ubuntu shell, then run the
default tests, benchmark and verifier. The image build may fetch packages. The
sandbox runs use no network and require the image to be present locally.

    docker build -t mergelens-base:py311 mergelens/runner
    uv run --offline --locked pytest
    bash scripts/run_toy_benchmark.sh
    bash scripts/verify_all.sh

See [prototype status](docs/STATUS.md) for stages, reporting conventions,
and any checks pending in this workspace.
