# Environment receipts

## Host and sandbox images

On 29 November 2026, the P0 preflight in `.pytest_cache/p0-e185bd3/`
found CPython 3.12.16 and 3.14.4 on the host. `uv.lock` has SHA-256
`b8b21919e1c3457d952679ce4a30cbce62b41528ada0c14880904cde5cf052d2`.
The host wheelhouse supports the verified Python 3.12 checkout.

Local `docker image inspect` through `SandboxRunner` reported the toy
image `mergelens-base:py311` at
`sha256:a40a822fe84d2938303c7c7c54b51a56952e281e4b09cee492ce0a70b74dac36`.
Its `mergelens/runner/requirements.txt` has SHA-256
`3dae6c7ae49d75f2b677194a8d14a8446208f67b20ffe107de3284442554125b`.
The toy image remains the verifier's default.

The 20 P1 and gate inventory candidates specify Python 3.8.3. During
the approved base-image build step, `docker buildx imagetools inspect
--raw docker.io/library/python:3.8.3-slim` resolved the Linux amd64
manifest. `docker buildx build --load --pull --platform linux/amd64
--network none` built the pinned interpreter base. The runner executed
an offline synthetic module with stdout `3.8.3` and exit status `0`.
It reported zero remaining MergeLens containers afterward.
[Official source](https://hub.docker.com/_/python) · [Source decision](decision-log.md#agent-decided-python-383-interpreter-base)

| Item | Recorded value |
| --- | --- |
| Upstream Linux amd64 manifest | `sha256:13af390c7ababf48b675e151c354de224f2ae6ec17ee08fe04ad3df8d0736501` |
| Local `mergelens-base:py383` image ID from `docker image inspect` | `sha256:91d6e21857dc00f322a2487637ec03eeb5d3dfefe6d313d3b90032b6135e2c9d` |
| Build recipe SHA-256 | `842d66fc8b580ed26c8bd4418066e505ba65d9dc9a177006ff98227f85e6db41` |
| Interpreter environment lock SHA-256 | `bb09c8bb7de72e397723c89ab9517cb8ecf8509433845c08761faec433302a6a` |

The environment lock is [python-3.8.3.json](environment-locks/python-3.8.3.json).
The local build log, generated Dockerfile and smoke evidence are in
`.pytest_cache/p0-e185bd3/python-3.8.3-um69tq3i/`. The base supplies
the interpreter. The case dependency artifact lock remains pending.
Rebuilds record and smoke-test the resulting local image ID.

## Case dependency input hashes

For each inventory row, `git --no-replace-objects -C external/BugsInPy show
"$pin:projects/$project/bugs/$case/requirements.txt"` supplied the bytes at
the pinned commit. Host Python's `hashlib.sha256` hashed the raw bytes and
the text decoded from UTF-16 and encoded as UTF-8 with LF line endings.
The captured output is in `.pytest_cache/p0-e185bd3/environment-inputs.txt`.
The digests identify version requests. A resolved artifact lock must cover
the actual transitive dependencies and wheel hashes for the target platform.

| Project and case IDs | Raw SHA-256 | Normalized SHA-256 |
| --- | --- | --- |
| Scrapy 1–5 | `d0c59c2ffe0ade81c4fb3d5d64a132d346e206b1891de0e57895aa146b0de6e0` | `79a9fa567c51125180445a793a9ff62b2f46c9075ef61cbec128736053a1a054` |
| Scrapy 6–10 | `d8aaad7afd6460a1b932e6292a786d14dbc719abb585c765ac05e21c97517e82` | `bc73fa8d6bfed16f58fd1d8acc14d48a98ab04f7aeb7382f1343cf0a624401c0` |
| FastAPI 1–3 | `1d6aee524e8baa45f5659fcb3be89e556b037d21e6fa8109595cef0c09eee596` | `d9c98a35295dc6d5cf4164df0fd9d68834537b41222414abaf0c314610dcc098` |
| FastAPI 4–7 | `b8b1f9c1c7ad13441d7972b6b866d0e1ea367c9cfc3b38aa6e65aeb7eb613e80` | `314b1f27b4e919f82cdb8f3b5bfc97fa587545b77a20d04c758f326a64aa6fca` |
| FastAPI 8–10 | `56d999acf8b530869e31a89fe73b17c1dc5a1f1292e61f4f3faa5913b0f10fb3` | `81e6260aae0c097f1f83fd2157943e21e59b4166599e767d1474df26b769ad2e` |

The host `ast.parse(..., feature_version=(3, 8))` grammar check passed
for the pytest harness and runner child copy and export snippets. The
harness SHA-256 is
`651e446d580f083403710c441722f17e426c290a58554826a5863282f44784fc`.
Keep the project-requested versions and record any later deviations
explicitly.

## P1 legacy harness

The local `mergelens-harness:py383` image was built with networking
disabled from the pinned Python 3.8.3 base, 12 hash-locked wheels, and
the MergeLens pytest plugin. `pip check` passed. The
[image receipt](environment-locks/python-3.8.3-legacy-harness.json)
records the Linux amd64 image ID, tool versions, and recipe and lock
hashes. The
[install recipe](environment-locks/python-3.8.3-legacy-harness.Dockerfile)
accepts `legacy-harness.lock`, `wheels/` and `mergelens_pytest.py` in its
build context. Use the
[recorded lock](environment-locks/python-3.8.3-legacy-harness.lock)
and fetch its wheels by hash from the approved PyPI sources during the
image build step. The build log, verified wheels, and source and install
contexts are in `.pytest_cache/p1-legacy-5isb3xal/`.
[Artifact source decision](decision-log.md#agent-decided-legacy-harness-artifact-sources)

In the synthetic fixture run `smoke-before-gpazl6cd`, pytest reported
two passes and Coverage 5.1 rejected `--data-file` on the JSON subcommand.
Run `smoke-after-s_65gfqb` used the runner's `COVERAGE_FILE` environment
variable. It returned the expected exact node IDs, phase durations and
distinct source lines for both tests, then confirmed sandbox cleanup.
The runner command output and generated artifacts are in the two run
directories under `.pytest_cache/p1-legacy-5isb3xal/`.
[Coverage option history](https://coverage.readthedocs.io/en/latest/changes.html#version-6-3-2022-01-25)

## FastAPI bug 4 dependency availability

Run `case-metadata-7wpj45yf` checked PyPI release metadata on Linux amd64
with Python 3.8.3. For the 92 pinned version requests, 81 had a matching
non-yanked wheel and 11 had no matching non-yanked wheel. The probe uses
wheel tags and the uploaded files' `Requires-Python` metadata. The build
recipe, probe, receipt and log are in the run directory under
`.pytest_cache/p1-legacy-5isb3xal/`. The receipt's SHA-256 is
`9d1cadddf6877fa493fe588fecceced2425820e3fc47e79f30aca6cd445c74f9`.

The saved `fastapi==0.55.1` request requires `starlette==0.13.2` while the
snapshot pins `starlette==0.12.9`. On this platform `uvicorn==0.11.5` also
requires `httptools==0.1.*` and `uvloop>=0.14.0`, which the snapshot omits.
Resolving a case image requires an explicit compatibility decision and
transitive artifact lock. The metadata probe downloaded no case dependency
artifacts. [FastAPI release metadata](https://pypi.org/pypi/fastapi/0.55.1/json) · [Uvicorn release metadata](https://pypi.org/pypi/uvicorn/0.11.5/json)

## Offline case dependency locks

The resolver uses pip in the exact local target image. Give it a UTF-8
file of unique `name==version` requests and a directory of local wheels.
Comments and blank lines are allowed. Include the case and harness pins
when resolving the final environment together. Pip ignores installed
packages during resolution, evaluates dependency markers on the target,
and selects a complete wheel closure. Direct URL dependencies are
rejected before pip runs. A successful result records each wheel's
filename and SHA-256, the request hash, and the target's image, pip
version and marker environment.

Verification compares the lock and wheel hashes to the receipt and
installs the selected wheels into a fresh virtual environment with
`--require-hashes`. Both operations use the sandbox's local-image and
network isolation settings. Verification finishes with `pip check`
and writes `verified-lock.json`. These receipts identify and verify the
staged bytes. Source provenance still comes from the approved inputs.

1. Reproduce the generated smoke using the Python 3.8.3 image already
   recorded in this checkout. Pytest retains the generated wheelhouse
   and the result and failure logs under the chosen run directory.

   ```bash
   cd /home/ayush_yadav/mergelens
   mkdir -p .pytest_cache
   work=$(mktemp -d "$PWD/.pytest_cache/wheel-lock-smoke-XXXXXX")
   .venv/bin/python -B -m pytest -q -m legacy_lock --basetemp "$work" tests/test_case_wheels.py
   ```

2. Resolve the generated inputs into a fresh directory with the harness
   image ID from the recorded environment receipt. Once the approved case
   wheels are ready, set `requests` and `wheelhouse` to their paths.

   ```bash
   fixture="$work/test_live_offline_wheel_lock_o0"
   requests="$fixture/requests.txt"
   wheelhouse="$fixture/wheels"
   image=$(.venv/bin/python -B -c 'import json; print(json.load(open("docs/environment-locks/python-3.8.3-legacy-harness.json"))["image_id"])')
   .venv/bin/python -B -m scripts.lock_case_dependencies resolve \
     --image "$image" --wheelhouse "$wheelhouse" --requests "$requests" \
     --output "$work/resolution"
   ```

3. Replay the bundle against the same staged wheelhouse and target.

   ```bash
   .venv/bin/python -B -m scripts.lock_case_dependencies verify \
     --image "$image" --wheelhouse "$wheelhouse" \
     --bundle "$work/resolution/artifacts" --output "$work/replay"
   ```

The generated run `legacy-lock-smoke-2` reproduced the same lock and
receipt twice, verified a fresh installation, and rejected conflicting
pins, a missing wheel, an altered wheel, and a direct URL requirement.
The command-line replay is recorded as `cli-smoke.log` in the same
`.pytest_cache/p1-wheel-lock/` evidence directory.

FastAPI bug 4 still needs its approved dependency resolution and wheels
for source-only releases. Give the resolver finished wheels, including
the outputs of the offline build step below where applicable.
The full case wheelhouse and installation have yet to be measured
against the existing 64 MiB sandbox checkout and scratch limits. Case
image assembly and provenance follow successful review of those inputs.

## Offline source wheel builds

Build one local source archive on the same pinned target. The build
checks the expected source SHA-256 before loading the backend, then
replays the separate build-tool lock into a fresh virtual environment.
Pip checks the archive's build requirements and builds without an index,
dependency resolution, or automatic build-tool installation. The
existing sandbox keeps networking off. The output includes the wheel
under its original filename and `source-build.json` with the source,
build lock and wheel hashes and target details.

1. Run the generated source-build test. It creates a fixture backend,
   locks that backend, builds a source tarball and resolves and replays
   the built wheel. It also exercises the bad-source-hash and missing
   build-tool cases.

   ```bash
   cd /home/ayush_yadav/mergelens
   mkdir -p .pytest_cache
   work=$(mktemp -d "$PWD/.pytest_cache/source-wheel-smoke-XXXXXX")
   .venv/bin/python -B -m pytest -q -m legacy_lock -k source_build \
     --basetemp "$work" tests/test_case_wheels.py
   ```

2. Build that generated archive through the CLI. For approved case
   inputs, use the source hash recorded at acquisition and the separate
   exact build-tool lock for that source release.

   ```bash
   fixture="$work/test_live_offline_source_build0"
   archive="$fixture/source/source-fixture-1.0.tar.gz"
   source_hash=$(sha256sum -- "$archive" | cut -d ' ' -f1)
   image=$(.venv/bin/python -B -c 'import json; print(json.load(open("docs/environment-locks/python-3.8.3-legacy-harness.json"))["image_id"])')
   wheel=$(.venv/bin/python -B -m scripts.lock_case_dependencies build \
     --image "$image" --wheelhouse "$fixture/tools" --bundle "$fixture/tools-lock/artifacts" \
     --archive "$archive" --source-sha256 "$source_hash" --output "$work/cli-build")
   printf '%s\n' "$wheel"
   ```

3. Copy the built wheel into a wheel-only runtime wheelhouse, then use
   the resolver and replay commands from the preceding section. Keep
   the source-build receipt with the other environment evidence.

Run `source-build-smoke-1` confirmed the tarball workflow, and
`cli-zip-build` produced the same generated wheel bytes from a ZIP.
Both receipts are under `.pytest_cache/p1-source-wheels/`.
The smoke covers a pure-Python package. Native source releases still
need their compiler and system dependencies pinned and verified. The
runner allows 64 MiB each for its checkout and scratch mounts,
8 MiB for combined artifact export, and 12 MiB of combined Docker client
capture. Measure the real build inputs
and outputs before choosing the build environment.

## Offline native wheel smoke

The source build accepts `--toolchain` and `--toolchain-sha256` together.
The sandbox verifies the `toolchain.json` hash, then checks every staged
file's SHA-256 and executable flag against the manifest. It makes the
pinned `bin/cc` available to the build backend through `CC` and records
the toolchain hash in `source-build.json`. The source archive, backend
wheel lock, and target image retain their separate pins.

The **TOY DATA** smoke `native-smoke-1` copied the installed WSL
GCC 15.2.0 frontend, GNU Binutils 2.46 assembler and linker, their
loader and libraries, and the required headers into a local toolchain.
The manifest pins 1,694 files and has SHA-256
`a53393013678f2808ae18d261d0d9ef4f3da6214a9fa69aa731beecce3685fab`.
The fixture compiler uses the Python headers in the Python 3.8.3 image.
The link step uses only the extension object, and `readelf` reported
no ELF `NEEDED` entries. The resulting `cp38-cp38-linux_x86_64` wheel
passed lock replay. Its extension returned `42` on Python 3.8.3
when loaded from the read-only repository mount, with the writable
scratch mount retaining `noexec`. The CLI reproduced the same wheel.
The build, runtime lock, ELF and import evidence is under
`.pytest_cache/p1-native-wheel/`.

1. Run the smoke on the WSL host with the existing local Python 3.8.3
   image and installed GCC, Binutils, libc, Linux and libcrypt
   development headers. The test generates its C source and backend.

   ```bash
   cd /home/ayush_yadav/mergelens
   mkdir -p .pytest_cache
   work=$(mktemp -d "$PWD/.pytest_cache/native-wheel-XXXXXX")
   .venv/bin/python -B -m pytest -q -m native_wheel \
     --basetemp "$work" tests/test_case_wheels.py
   ```

2. Rebuild the generated wheel using the same source, toolchain and
   build lock. Preserve the manifest and its hash as a pair when
   reusing that toolchain. A new WSL compiler installation makes a
   new pin.

   ```bash
   fixture="$work/test_live_native_wheel_on_pyth0"
   archive="$fixture/source/source-fixture-1.0.tar.gz"
   toolchain="$fixture/toolchain"
   source_hash=$(sha256sum -- "$archive" | cut -d ' ' -f1)
   toolchain_hash=$(sha256sum -- "$toolchain/toolchain.json" | cut -d ' ' -f1)
   image=$(.venv/bin/python -B -c 'import json; print(json.load(open("docs/environment-locks/python-3.8.3-legacy-harness.json"))["image_id"])')
   .venv/bin/python -B -m scripts.lock_case_dependencies build \
     --image "$image" --wheelhouse "$fixture/tools" --bundle "$fixture/tools-lock/artifacts" \
     --archive "$archive" --source-sha256 "$source_hash" \
     --toolchain "$toolchain" --toolchain-sha256 "$toolchain_hash" \
     --output "$work/cli-build"
   ```

The local compiler wrapper supports the fixture's compile and link
operation. The actual case's native dependencies require their own
validated sysroot, compiler flags and runtime libraries.

## Offline runtime image assembly

Assembly takes a verified wheel bundle, its replay receipt, the local
wheelhouse and the exact local base image ID. It stages the selected
wheels after checking their hashes against the lock. Docker exports the
base to a local OCI layout. Assembly verifies the layout's blob hashes
and image ID before passing it to BuildKit as a local named context.
BuildKit loads the result into the local daemon and runs the install
steps without networking.

The image installs the lock into `/opt/mergelens-venv` as UID `10001`,
uses `--require-hashes` and `--no-deps`, and runs `pip check`. The
final stage copies the verified environment and the MergeLens pytest
plugin. The assembly archives the Dockerfile, build log, bundle and
replay hashes, and the exact resulting image ID in `runtime-image.json`.

1. Replay the wheel lock on the same base image. The generated
   `runtime-smoke-6orbe11l` run contains the wheelhouse, bundle and
   replay receipt for a compiled fixture and the legacy pytest harness.

2. Assemble from those inputs into a new directory.

   ```bash
   cd /home/ayush_yadav/mergelens
   fixture="$PWD/.pytest_cache/p1-runtime-image/runtime-smoke-6orbe11l"
   work=$(mktemp -d "$PWD/.pytest_cache/runtime-image-XXXXXX")
   image=$(.venv/bin/python -B -c 'import json; print(json.load(open("docs/environment-locks/python-3.8.3-legacy-harness.json"))["image_id"])')
   .venv/bin/python -B -m scripts.assemble_case_image \
     --image "$image" --wheelhouse "$fixture/wheels" \
     --bundle "$fixture/resolved/artifacts" \
     --replay "$fixture/verified/artifacts/verified-lock.json" \
     --output "$work/assembly"
   ```

3. Use the resulting `image_id` with `SandboxRunner` for execution.
   Reproduce the generated assembly and sandbox smoke in this checkout
   with the saved local smoke script.

   ```bash
   .venv/bin/python -B -c 'import runpy; runpy.run_path(".pytest_cache/p1-runtime-image/replay-smoke.py", run_name="__main__")'
   ```

**TOY DATA** run `runtime-smoke-6orbe11l` installed 13 wheels on
Python 3.8.3. The sandbox ran `test_native.py::test_native` as UID
`10001` from the installed environment. The test imported the compiled
fixture and returned `42`. The per-test coverage export also passed.
The build and runtime receipts are under
`.pytest_cache/p1-runtime-image/runtime-smoke-6orbe11l/`.

The committed assembler rerun `runtime-smoke-n565y4f5` produced the
image used for **TOY DATA** staged run `assembled-pilot-w30lp5ow`.
That run exercised native imports during the complete staged pipeline,
saved rankings before collecting changed outcomes, and recorded two
positives in Setting A and three in Setting B. Its manifest, run record
and replay script are under `.pytest_cache/p1-runtime-image/`. The
case image still depends on the approved FastAPI environment inputs.

## Rebuild the interpreter base locally

Run with the existing offline host environment in the repository during
the approved image build window. The Docker client wrapper restricts the
daemon endpoint to a local Unix socket and isolates client configuration.

```bash
cd /home/ayush_yadav/mergelens
mkdir -p .pytest_cache
work=$(mktemp -d "$PWD/.pytest_cache/python-3.8.3-rebuild-XXXXXX")
cat > "$work/Dockerfile" <<'EOF'
FROM docker.io/library/python@sha256:13af390c7ababf48b675e151c354de224f2ae6ec17ee08fe04ad3df8d0736501
RUN ["/usr/local/bin/python", "-I", "-c", "import sys\nassert sys.version_info[:3] == (3, 8, 3)\nprint(sys.version.split()[0])\n"]
USER 10001:10001
EOF
.venv/bin/python -B - "$work" <<'PY'
from pathlib import Path
import sys
from mergelens.runner import SandboxRunner

work = Path(sys.argv[1])
runner = SandboxRunner()
result = runner._docker(
    "buildx", "build", "--load", "--pull", "--platform", "linux/amd64",
    "--network", "none", "--file", str(work / "Dockerfile"),
    "--tag", "mergelens-base:py383", str(work), timeout=480,
)
print(result.stdout, end="")
print(result.stderr, end="", file=sys.stderr)
if result.returncode:
    raise SystemExit(result.returncode)
image = runner._docker("image", "inspect", "--format", "{{.Id}}", "mergelens-base:py383")
print(image.stdout, end="")
raise SystemExit(image.returncode)
PY
```
