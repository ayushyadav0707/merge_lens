# MergeLens

## Benchmark manifest

`mergelens.bench.manifest` defines `CaseRecord` and provides `append_case(path, case)`
and `read_manifest(path)`. The manifest stores one validated case per JSONL line in
TDD field order. Appends reject duplicate case IDs. Reads report the line number
of any invalid record.

Every record has all 16 keys. Accepted cases have a null `exclusion_reason`.
Excluded cases require an approved reason and may have null environment and
reproduction values.

Run the tests from the repository root with Python 3.12 and uv.

```sh
uv run pytest
```
