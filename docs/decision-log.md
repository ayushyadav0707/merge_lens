
# Decision log

## AGENT-DECIDED Third-project inventory acquisition

- Date — 29 November 2026 IST.
- Decision — Inspect the issue metadata for pandas and spaCy in
  PyBugHive offline dump v1.0.0 part 1, DOI `10.5281/zenodo.8339477`.
  Approve bounded HTTPS reads of `pandas.zip` and `spaCy.zip` at
  `https://zenodo.org/records/8339477/files/` during a dedicated build.
  Export metadata and its hashes for provenance. Leave archived
  executables and environments unopened.
- Evidence — The publisher's catalogue lists 43 pandas and 11 spaCy
  cases. Both projects have archives in the licensed deposit. The
  catalogue listing provides capacity estimates, while the versioned
  metadata and a sandbox preflight determine eligibility.
  [Deposit](https://zenodo.org/records/8339477) · [Project catalogue](https://pybughive.github.io/details.html)
- Alternatives — Scrapy and Cookiecutter have two cases each in the
  catalogue, and the NumPy archive contains one. These counts offer
  little headroom for the confirmatory sample.
- What would change it — Metadata or runtime evidence that a project
  cannot support the pinned pytest workflow within its case budget.
- Owner confirmation or override — Pending. Selection follows the
  recorded post-gate criteria.

## AGENT-DECIDED Publisher Git inventory fallback

- Date — 29 November 2026 IST.
- Decision — Acquire the PyBugHive publisher's Git inventory in an
  acquisition-only Docker build. Record its Git revision and inventory
  hash. Read the JSON as data.
- Evidence — The pandas archive's final 65,558-byte range lacked a ZIP end
  record in two bounded attempts. The publisher also hosts a JSON inventory
  in its Git repository. Use it for exact case pins and record the source
  revision per case. [Publisher repository](https://github.com/pybughive/pybughive)

## AGENT-DECIDED pandas as third project

- Date — 29 November 2026 IST.
- Decision — Pin `pandas-dev/pandas` using the publisher's 43-issue
  inventory at Git revision `b62d56c19395c31eda9b9071ed6ad79cbf07f990`.
  Fetch pinned Git objects from `https://github.com/pandas-dev/pandas.git`
  only in the acquisition build. Resolve the first runtime from
  hash-checked PyPI wheels. Try the pinned CPython 3.7.17 base to retain
  NumPy 1.16.0, which has a compatible Linux wheel for this interpreter.
  Verify native build inputs and run pytest offline in the case sandbox.
- Evidence — The pandas queue specifies pytest modules. The Black and
  Poetry queues supply at most 34 new cases. The 11 spaCy entries would
  bring that ceiling to 45. pandas leaves room for exclusions.
  [Pinned publisher inventory](https://github.com/pybughive/pybughive/blob/b62d56c19395c31eda9b9071ed6ad79cbf07f990/dataset/pybughive_current.json) ·
  [NumPy 1.16.0 wheels](https://pypi.org/project/numpy/1.16.0/#files)
- What would change it — The first pinned builds and test runs establish
  whether pandas can support reproducible enrollment within the case limits.
- Alternatives — spaCy has an accessible archive but cannot support the
  sample size on its own. A pandas scratch install exhausted the 64 MiB
  mount. Retry with the existing offline, hash-checked image recipe.
- Compiler base — Use Docker Official Image `python:3.7.17-bullseye`
  for native compilation, linux/amd64 manifest
  `sha256:47287d2f807e18545ef0c10941cc884835970fc9da43debabad1461b2782adde`.
  The compiler probe confirmed that the slim variant has no GCC or
  binutils. Keep CPython, NumPy and Cython pins and build the extensions
  within the same runtime sandbox with the full image.
  [Pinned compiler image](https://hub.docker.com/layers/library/python/3.7.17-bullseye/images/sha256-47287d2f807e18545ef0c10941cc884835970fc9da43debabad1461b2782adde)
- Owner confirmation or override — Pending. Continue under the explicit
  instruction to enroll pandas.

## AGENT-DECIDED Black dependency correction

- Date — 29 November 2026 IST.
- Decision — Acquire `appdirs==1.4.3` and `attrs==18.1.0` from
  `https://pypi.org/` and `https://files.pythonhosted.org/` during the
  wheel-only build. Verify selected wheels against the case's
  `Pipfile.lock` before constructing any missing runtime variant.
- Evidence — Black #130, #133 and #141 failed collection in the older
  Black image because it lacked appdirs. Later pinned cases also change
  attrs from 17.4.0 to 18.1.0.
- Black #329 and adjacent pins add `toml==0.9.4`. Acquire the sdist from
  the same PyPI hosts, verify the exact SHA-256 in the upstream lock,
  then build its wheel in the offline source sandbox.
- Alternatives — Keep the earlier image for cases whose own pins match
  it, and keep each failed attempt and its receipt for diagnosis.
- What would change it — A different case lock or pytest collection
  evidence that the correction is insufficient.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Later Poetry dependency closure

- Date — 29 November 2026 IST.
- Decision — Resolve only the later Poetry case's pinned dependencies
  from checksummed wheels acquired in a separate Docker build from
  `https://pypi.org/` and `https://files.pythonhosted.org/`. Preserve
  the previous wheelhouse and runtime for earlier cases.
- Evidence — Poetry #3303 uses a different upstream dependency lock
  from #3224 and #3263. The fixed and parent snapshots are pinned.
  Its `poetry-core==1.1.0a0` is a Git dependency at
  `5d5251c427aacedcf54f9743635a8124e5a26151`. Acquire that exact
  commit from `https://github.com/python-poetry/poetry-core.git`
  in the acquisition build and build its wheel offline.
- Alternatives — The earlier Poetry environment applies where its
  dependency lock matches. A sandbox import or test failure in the new
  lock needs its own receipt.
- What would change it — A viable wheel is missing or has a hash
  mismatch against the pinned source.
- Owner confirmation or override — Pending.

## AGENT-DECIDED P6 analysis dependencies

- Date — 29 November 2026 IST.
- Decision — Pin scikit-learn 1.5.2, NumPy 2.1.3, SciPy 1.14.1,
  joblib 1.4.2 and threadpoolctl 3.5.0 for the Linux CPython 3.12
  research environment. Download wheels only from the PyPI JSON API
  and its artifact host during an acquisition build. Keep the study
  closure separate from the prototype's lock.
- Evidence — These versions support the research interpreter. The
  candidate uses standardized features and balanced logistic
  regression under the frozen project-and-time split.
  [Estimator documentation](https://scikit-learn.org/1.5/modules/generated/sklearn.linear_model.LogisticRegression.html)
- Alternatives — A later version or source build would require a new
  exact wheel closure and a recorded version decision.
- What would change it — An unavailable compatible wheel or a
  failed offline validation.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Early freeze and ADJUST gate verdict

- Date — 29 November 2026 IST.
- Decision — Close the gate on the owner's instruction to advance
  the checkpoints. Apply the recorded thresholds and return ADJUST.
  Use Setting B APFD as primary on new real cases and retain Setting A
  yield and defined scores as secondary. Use the draft's relative
  cutoffs in the frozen plan.
- Evidence — The ten-case sample finished across Black and Poetry.
  Setting A had zero positive cases. Setting B had positives in all
  ten. Its baseline coverage APFD was 0.970, leaving limited headroom.
  [Gate memo](gates/gate-memo.md) · [Frozen plan](analysis-plan.md)
- Alternatives — GO requires six Setting A-positive cases. STOP or
  SWITCH applies when the sample minimum is unmet or setup still
  dominates. Retaining Setting A as primary would yield no scorable
  cases in the feasibility sample.
- What would change it — Corrected provenance or labels could justify
  rerunning the decision rule. Any future endpoint change requires
  a dated deviation before affected analyses. [Deviation record](deviations.md)
- Owner confirmation or override — The owner advanced the calendar
  checkpoints. The owner may overrule the recorded scope prospectively.

## AGENT-DECIDED Scoped coverage export for an oversized case

- Date — 29 November 2026.
- Decision — Retry Poetry #2657 with a per-test context export for
  all Python paths touched by the pinned source patch. Collect the
  full fixed-suite coverage database and use the same stable test
  population and fixed durations. Record the export scope before
  ranking. The general-purpose rank CLI requires full-coverage inputs.
- Evidence — The original run reached full fixed coverage collection.
  The 1,028,096-byte coverage database fit, but exporting all JSON
  contexts hit `artifact exceeds remaining export budget`. The
  production-tree export also exceeded the cap. The affected module's
  per-test context export was 25,178 bytes.
- Alternatives — Raising the transfer cap would weaken the established
  artifact bound. A compressed full exporter could retain reuse across
  diffs but would change the runner and stored-artifact contracts.
- What would change it — A scoped export that still exceeds the bound,
  an unsupported path, or a ranker that needs coverage outside the
  patch coordinates.
- Owner confirmation or override — Pending. This decision applies
  before the analysis-plan freeze and uses only fixed-state evidence.

## AGENT-DECIDED Relative documentation links at pinned revisions

- Date — 29 November 2026.
- Decision — Permit an explicit list of unchanged Markdown or
  reStructuredText documentation links under `docs/` in staged
  cases. Require exact Git link blobs at both pins, relative targets,
  and resolution inside the snapshot. Keep them as links during
  staging. Record their paths in the reproduction receipt.
- Evidence — Black #74 and #80 contain absolute workstation-specific
  links and failed the original source-provenance check. The next
  reserve, Black #95, pins unchanged repository-relative links,
  including generated documentation paths that can be dangling locally.
- Alternatives — Copying target files in place of the links would
  change tracked bytes and modes. Allowing arbitrary symlinks would
  broaden the sandbox trust boundary.
- What would change it — A changed, non-documentation, untracked or
  externally resolving link. Those inputs are rejected.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Changed test data in a source-only reversal

- Date — 29 November 2026.
- Decision — Keep explicitly named fixed test data in the reversed
  checkout and record the consuming pytest nodes before running the
  case. Require committed fixed bytes and modes, confirm that the
  data differs at the buggy pin, and require all listed consumers to
  be collected. Only the named consumers lose Setting A eligibility.
  Their stable outcomes can still contribute to Setting B.
- Evidence — For Black #46, the upstream fix changes
  `tests/expression.py`, which contains the before/expected formatter
  samples. Both `test_expression` and `test_is_python36` read that
  fixture. The fixture is not a pytest test module. Its fixed version
  intentionally contains grammar samples and is omitted from AST
  analysis.
- Alternatives — Reverse the data with the source, losing the updated
  regression input. Treating the unchanged test module alone as
  sufficient for Setting A would give credit to a changed input.
  Excluding the entire module would discard other unchanged tests.
- What would change it — Additional consumers in pinned source or an
  unreliable fixture-dependency mapping. Record any updated mapping
  before the affected attempt.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Second Black CLI comparison

- Date — 29 November 2026.
- Decision — Acquire exactly one additional upstream Black commit,
  `d3cc63316b10c3ddc0e6a97a71130f30598ba5ef`, from
  `https://github.com/psf/black.git` during a dedicated acquisition
  build. Compare the pilot's fixed revision with the two known ancestors.
  Reuse its archived fixed coverage and test history for both diffs.
- Evidence — The saved buggy commit names this SHA as its first parent.
  Both comparisons have the same coverage-bearing base. The CLI
  requires unchanged tracked bytes and modes for each explicitly named
  grammar fixture.
- Alternatives — A generated second diff would test behaviour on
  invented changes. A second independent real case must wait for the
  gate queues and its pinned environment.
- What would change it — A failed provenance check, changed grammar
  fixtures, or an unavailable exact upstream commit.
- Owner confirmation or override — Pending. These comparisons measure
  CLI behaviour and ranking cost on Black, separately from gate sampling.

## AGENT-DECIDED Mutation feasibility pilot

- Date — 29 November 2026.
- Decision — Use Python's AST for a bounded source mutation pilot in
  Black Primer's result summarizer. Negate up to five covered branch
  conditions, at most one per line, with selection seed 417. Stage each
  mutant as a separate source snapshot and run only the stable,
  unchanged Black tests through the pinned image and sandbox. Retain
  per-mutant test observations and classify setup and collection errors
  separately from test kills.
- Evidence — The historical Black run already produced fixed coverage
  and unchanged test IDs in the exact Python 3.8.3 image. Pure branch
  negations in the summary function exercise instrumentation and kill
  accounting with no new environment dependencies.
- Alternatives — Mutatest 3.1.0 supports Python 3.8 and writes to
  `__pycache__`. Mutmut 2.4.4 and Cosmic Ray 8.3.7 declare Python
  3.7 or newer. Supporting their mutation workflows in the sandbox would
  require separate locked environments and writable staged copies.
  [Mutatest](https://pypi.org/project/mutatest/3.1.0/) · [Mutmut](https://pypi.org/project/mutmut/2.4.4/) · [Cosmic Ray](https://pypi.org/project/cosmic-ray/8.3.7/)
- What would change it — Insufficient eligible targets, poor kill yield,
  or a demonstrated offline integration offering broader operators
  within the same limits.
- Owner confirmation or override — Pending. The pilot's yield describes
  this selected module and operator. Setting M still requires
  module-stratified sampling and evaluation after the gate.

## AGENT-DECIDED PyBugHive gate inventory source

- Date — 29 November 2026.
- Decision — Stage inventory inputs from PyBugHive offline dump v1.0.0
  part 1, DOI `10.5281/zenodo.8339477`. Approve network access during
  the dedicated acquisition build for `psf-black.zip` and `poetry.zip`
  under `https://zenodo.org/records/8339477/files/`. Compare the publisher
  checksums and record SHA-256 for any downloaded archives. Keep bundled
  environments as reference inputs. Run cases in the MergeLens sandbox.
- Evidence — The pinned CC BY 4.0 deposit lists both archives. Black
  #1493 reproduced using its licensed upstream commits. The public
  catalogue has enough candidate issues for both queues, subject to
  inspection of the licensed archive contents.
  [Pinned deposit](https://zenodo.org/records/8339477) · [Catalogue](https://pybughive.github.io/details.html)
- Alternatives — BugsInPy's metadata terms remain unresolved.
  PyBugHive's Scrapy catalogue has two issues, below the intended
  five-case queue per project.
- What would change it — Fewer than five eligible cases in either pinned
  file, inconsistent source provenance, or incompatible upstream terms.
- Owner confirmation or override — Pending. Queue membership and pilot
  eligibility will be recorded before any case is enrolled.

## AGENT-DECIDED Gate queues and first environment inputs

- Date — 29 November 2026.
- Decision — Use Black and Poetry with the five lowest numeric issue
  IDs as primary slots and the next five as reserves. Keep the prior
  Black #1493 pilot outside the sample. Approve build-only access to
  `https://github.com/psf/black.git` and
  `https://github.com/python-poetry/poetry.git` for the queued exact
  Git pins. Compare archived and upstream provenance before staging.
- Evidence — The versioned archive metadata contains 38 Black and
  11 Poetry issues. Black's archived install instructions specify
  Python 3.7 and Poetry's specify Python 3.8. The first Black
  environment uses Docker's Linux amd64 Python 3.7.17 slim Bullseye
  base pinned to manifest
  `sha256:ea8897698c0955ba96144bd2b7310ef7884ccce4db7a1f97ffc21fb8b89d1673`.
  The verified Poetry #2657 archive records Python 3.8.17. Match it
  with Docker's Linux amd64 Python 3.8.17 slim Bullseye image, manifest
  `sha256:c7130a9f3b8e8fa05b093176445ae20d695482c3cca664ee1a69557a05c55e27`.
  Acquire Python wheels or source distributions during builds from
  official PyPI metadata and hash-verified artifact endpoints.
  [Pinned queue](gate-inventory.md) · [Black Python image](https://hub.docker.com/layers/library/python/3.7.17-slim-bullseye/images/sha256-ea8897698c0955ba96144bd2b7310ef7884ccce4db7a1f97ffc21fb8b89d1673) · [Poetry Python image](https://hub.docker.com/layers/library/python/3.8.17-slim-bullseye/images/sha256-c7130a9f3b8e8fa05b093176445ae20d695482c3cca664ee1a69557a05c55e27)
- Alternatives — Using archive folder order would enroll the most
  recent listed issues first. Counting Black #1493 would include an
  issue outside the primary and reserve lists.
- What would change it — A verified provenance mismatch or a dated
  owner override before affected cases enter the sample.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Bounded coverage artifact transfer for the Black pilot

- Date — 29 November 2026
- Decision — Allow up to 8 MiB of aggregate artifacts and 12 MiB of
  combined Docker client output per invocation. Keep both limits finite
  and apply the existing total-budget and cleanup checks.
- Evidence — The Black #1493 fixed suite passed 143 tests across three
  baseline runs. Its full per-test coverage JSON was 5,324,126 bytes.
  Export failed under the toy-era 1 MiB artifact cap. The new regression
  test verifies transfer of a 5.6 MB artifact with its base64 output
  bounded. [Pilot coverage evidence](replacement-pilot.md#local-preparation-evidence)
- Alternatives considered — Filtering coverage to only the changed
  production file would alter the stored coverage data. Compressing it
  would require another in-sandbox export helper. The measured full
  coverage file fits within the larger explicit artifact limit.
- What would change this decision — A real case exceeds the new cap or
  repeated case output shows that the broader transfer allowance is
  unnecessary.
- Owner confirmation or override — The owner requested completion of
  the Black pilot and may overrule these runner limits.

## AGENT-DECIDED Black #1493 dependency acquisition and mounted source

- Date — 29 November 2026
- Decision — Use the existing pinned Python 3.8.3 harness on Linux
  amd64. During a dedicated acquisition build, use only the official
  PyPI release metadata at `https://pypi.org` and the corresponding
  wheel URLs at `https://files.pythonhosted.org`. Request exact versions
  of the Black runtime dependencies, the BlackD extra used by upstream
  CI, and the transitive dependencies. Verify the release SHA-256 values
  and stage only compatible wheels. Resolve, replay, and assemble the
  runtime offline.
- Evidence — The pinned Black CI used Python 3.8 and installed `.[d]`.
  Its Git tree includes `src/black` and the other packages, while the
  original packaging build generates the untracked `_black_version`
  module. Supply the shared pilot version `0+g2471b925` and a plain
  `/repo/src` path entry in a local, hash-locked support wheel. Check the
  imported paths and expected pytest node before any benchmark run.
  [Pinned environment inputs](replacement-pilot.md#environment-preparation)
- Alternatives considered — Installing a Black release wheel would
  risk testing its installed implementation after reversing the
  checkout. The support wheel lets both runs import the mounted source.
- What would change this decision — An unsatisfied pin, missing target
  wheel, or failure of the source-origin or collection check. Record
  any revised inputs before reading reversed outcomes.
- Owner confirmation or override — The owner requested the dependency
  lock, offline build and pilot. The owner may overrule the environment
  choice.

## AGENT-DECIDED Black replacement pilot source

- Date — 29 November 2026
- Decision — Select Black #1493 as the P1 replacement candidate and
  pin the licensed upstream trees for source and tests. Limit this
  preparation's downloads to `https://github.com/psf/black.git` for
  PR #1518's fixed commit and first parent. Use PyBugHive as the
  discovery reference. Defer dependency builds and the gate inventory
  until the exact inputs are verified.
- Evidence — Black's maintainers merged PR #1518 with a regression
  test. The pinned trees carry identical MIT licences and identical
  vendored parser notices. The source-only reverse patch matched
  the buggy revision with the fixed regression module preserved.
  PyBugHive cites the case and its versioned v1.0.0 offline deposit
  states CC BY 4.0. [Upstream fix](https://github.com/psf/black/pull/1518) ·
  [Licence and pins](replacement-pilot.md)
- Alternatives considered — Wait for BugsInPy terms or acquire the
  bundled PyBugHive environments. The upstream trees provide the
  focused case inputs and an auditable parent-to-fix diff.
- What would change this decision — A licence mismatch at the pinned
  revisions or reproduction failure under the existing pilot protocol.
- Owner confirmation or override — The request authorized finding
  a licensed replacement. The owner may overrule the selected case.

## AGENT-DECIDED Explicit syntax fixture paths for the Black pilot

- Date — 29 November 2026
- Decision — Exclude four named raw grammar fixtures from fixed-tree
  AST analysis for Black #1493. Require identical tracked bytes and
  modes across the pinned commits. Keep the fixtures in both snapshots
  and preserve them during test execution.
- Evidence — AST parsing stopped at `tests/data/async_as_identifier.py`.
  With the four verified fixture paths supplied, static analysis
  identified `find_project_root`. Both revisions passed tree verification.
  [Static preparation evidence](replacement-pilot.md#local-preparation-evidence)
- Alternatives considered — Parse every `.py` file or ignore all syntax
  failures. Explicit paths preserve analysis coverage of production and
  collected test modules.
- What would change this decision — A fixture changes across the pins
  or pytest collects it as a test module. MergeLens rejects those cases.
- Owner confirmation or override — The owner may overrule the fixture
  scope before the Black pilot.

## AGENT-DECIDED Replay reports from completed staged archives

- Date — 29 November 2026
- Decision — Use the completed staged archive as the reporting input.
  Validate its run, manifest and fixed-history binding, replay the
  metrics from the saved orders and labels, and export both formats
  to a fresh destination. Preserve exclusions and undefined scores.
- Evidence — The export of `assembled-pilot-w30lp5ow` returned
  byte-identical Markdown and JSON on replay. The source hashes
  matched before and after. Generated regressions exercised accepted
  cases, exclusions and inconsistent saved inputs.
  [Report procedure](next-steps-real-cases.md#report-a-completed-staged-case)
- Alternatives considered — Rerun the sandbox to produce a report or
  summarize only the in-memory case outcome.
- What would change this decision — A frozen analysis plan with
  different metrics or cutoffs. Bind later reports to that plan and
  the corresponding run receipts.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Offline image assembly from a verified lock

- Date — 29 November 2026
- Decision — Supply the pinned local Docker image to BuildKit as a
  hash-checked OCI layout. Assemble only the verified wheel closure
  with networking disabled. Install into an isolated non-root venv
  and record the resulting local image ID for sandbox execution.
- Evidence — **TOY DATA** run `runtime-smoke-6orbe11l` used the
  assembled image for a native import, pytest observation and coverage
  export on Python 3.8.3. [Image assembly](environments.md#offline-runtime-image-assembly)
- Alternatives considered — Resolve a base tag during image assembly
  or install directly into the base image's Python environment.
- What would change this decision — An approved environment requiring
  different Python, system packages or verified native runtime
  libraries. Record its exact base and dependency inputs.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Pinned native toolchain for the generated wheel

- Date — 29 November 2026
- Decision — Use a hash-pinned copy of the local WSL compiler
  components for the generated C extension. Compile inside the
  Python 3.8.3 sandbox using its Python headers. Keep the scratch mount
  `noexec` and load the verified native module from the read-only
  repository mount.
- Evidence — `native-smoke-1` built and replayed a platform-tagged
  wheel. It contained an ELF extension with no `NEEDED` entries and
  returned `42` on Python 3.8.3. `cli-native` reproduced its bytes
  from the same pins. [Native build evidence](environments.md#offline-native-wheel-smoke)
- Alternatives considered — Fetch a compiler image, compile the
  extension outside the sandbox, or allow executable scratch.
- What would change this decision — A real case build needing a
  matched target sysroot or other native libraries. Verify and pin
  that actual toolchain before using it.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Offline source wheel builds

- Date — 29 November 2026
- Decision — Build a source archive in the target sandbox after
  checking its expected SHA-256 and replaying a separate build-tool
  lock. Disable pip's automatic build dependency installation.
  Record the archive, tool lock and wheel hashes before resolving
  the runtime wheel lock.
- Evidence — Generated run `source-build-smoke-1` built a tarball
  and replayed the wheel, and rejected a wrong source hash and an
  unavailable build-tool version. The `cli-zip-build` run produced
  the same wheel from a ZIP. [Build procedure](environments.md#offline-source-wheel-builds)
- Alternatives considered — Let pip install build dependencies
  automatically or allow source builds during runtime resolution.
- What would change this decision — A native dependency needing a
  pinned compiler or an artifact that exceeds the sandbox limits.
  Record the chosen build toolchain, platform and approved inputs
  before building that dependency.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Offline dependency locks from local wheels

- Date — 29 November 2026
- Decision — Resolve exact requests and their transitive dependencies from
  already-built local wheels on the pinned target image. Record the chosen
  wheel bytes and marker environment. Replay with hash enforcement in a
  fresh virtual environment before using a case lock.
- Evidence — Generated run `legacy-lock-smoke-2` selected its
  Python-conditional transitive wheel, produced byte-identical artifacts
  on repeat resolution and passed `pip check` on replay. The same run
  rejected conflicting, missing, altered and direct-URL inputs.
  [Offline lock workflow](environments.md#offline-case-dependency-locks)
- Alternatives considered — Resolve on the host Python, verify against
  packages already installed in the harness, or allow pip to build source
  distributions while resolving.
- What would change this decision — A verified need for a separate
  offline source-wheel build or a larger wheelhouse than the runtime
  sandbox can stage. Record the applicable toolchain and build boundary
  before assembling the real case image.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Offline pilot case inputs

- Date — 29 November 2026
- Decision — Use the shared case pipeline with locally staged inputs,
  a verified lock hash, an exact image ID and a new output directory.
  Require the designated test module in every fixed observation while
  keeping full-suite collection. Record accepted and excluded outcomes
  through the existing case and run schemas.
- Evidence — The scripted staged-pilot tests cover both outcomes,
  environment validation and missing required test collection. The live
  **TOY DATA** run `legacy-6cq3vi6t` exercised the shared path on the
  pinned Python 3.8.3 harness.
  [Staged pilot interface](next-steps-real-cases.md#offline-single-case-execution)
- Alternatives considered — Add a separate real-case execution pipeline
  or write a BugsInPy importer before reviewing its approved inputs.
- What would change this decision — The approved case requires a pinned
  test injection procedure, a different collection invocation or shared
  test resources beyond its collected test modules.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Pilot cost measurement scope

- Date — 29 November 2026
- Decision — Measure command and case wall times with a monotonic clock.
  Count logical bytes of the saved case artifacts when the case completes.
  Keep these measurements in execution and case evidence receipts.
  Measure installation, setup, image storage and peak scratch separately.
- Evidence — Scripted accepted and excluded cases verified the time and
  byte accounting. The live **TOY DATA** run `toy-case-cost-oo8kgdmq`
  exercised the receipts through SandboxRunner. [Cost evidence](next-steps-real-cases.md#cost-evidence)
- Alternatives considered — Use only the full-run start and end times
  or include the Git and sandbox staging directories in artifact size.
- What would change this decision — A later reporting requirement for
  allocated disk blocks or temporary storage high-water measurements.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Pinned pilot snapshots and patch provenance

- Date — 29 November 2026
- Decision — Before sandbox execution, compare both staged snapshots
  against the pinned Git trees. Check the file inventory, raw blob
  hashes and executable bits. After reversal, require the buggy tree
  with permitted fixed bytes only at explicitly listed test modules.
  Use one captured patch for application, ranking and the SHA-256 in
  `reproduction.json`. Record the fixed test paths preserved by reversal.
- Evidence — Generated regressions in `.pytest_cache/p1-revision-proof/`
  showed that changed snapshots entered the sandbox and a patch that
  produced a different source tree reached changed test collection.
  The focused suite confirmed the new checks, including rejection
  before ranking when Git applied the patch but the resulting tree
  differed. [Pilot readiness](next-steps-real-cases.md#revision-verification)
- Alternatives considered — Trust the checkout's HEAD or trust Git's
  patch-apply verdict. An alternative based on all patch paths would
  miss production changes absent from an incomplete patch.
- What would change this decision — A supported case requiring an
  explicit materialization policy for links, submodules or transformed
  blobs, or an approved test allowlist that includes shared test resources.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Setting A with source-only reverse patches

- Date — 29 November 2026
- Decision — Determine Setting A eligibility by comparing each fixed test
  module with the same path at the actual buggy revision. Include stable
  tests from byte-identical modules. For Setting B, run all stable fixed
  tests on the reversed source. Keep the buggy revision reference
  separate from that execution tree. Before reporting a real source-only
  result, record the applied patch's hash and scope and verify the
  reversed production files against the pinned buggy revision.
- Evidence — TDD section 6.1 defines Setting A against the buggy
  revision. The synthetic `source-only` regression exposed a fixed-only
  test incorrectly counted as a Setting A positive when the patch left
  its module in the reversed tree. The focused suite passed after
  isolating the revision reference. Evidence is in `source-only-red.log`
  and `source-only-green.log` under `.pytest_cache/p1-legacy-5isb3xal/`.
  The live toy smoke `source-only-docker-nyu00h0l` confirmed the result
  with Docker. The generated full patch and both Git commits matched
  the same case in the saved toy demo.
  [Technical design](MergeLens%20Technical%20Design%20Document.md)
- Alternatives considered — Infer test eligibility from patch contents or
  compare individual functions within modified test modules. Module-level
  byte equality also covers changes to imports and helpers in the module.
- What would change this decision — A validated eligibility rule that
  accounts for changes to shared test fixtures or detects unchanged
  tests in edited modules. Record any revision before using it for
  reported results.
- Owner confirmation or override — Pending.

## AGENT-DECIDED P1 dependency snapshot handling

- Date — 29 November 2026
- Decision — Preserve the pinned FastAPI bug 4 snapshot as input evidence.
  Resolve the conflict only after the case checkout's package metadata
  can be examined under applicable terms. Record any resulting pin or
  installation change before a case run, with evidence for the choice.
  Pin and verify any required source-wheel builds separately and offline.
- Evidence — The Linux amd64 Python 3.8.3 metadata probe
  `case-metadata-7wpj45yf` found a FastAPI/Starlette pin conflict,
  missing Linux Uvicorn dependencies, and 11 release requests without
  target wheels. [Environment evidence](environments.md#fastapi-bug-4-dependency-availability)
- Alternatives considered — Replace the Starlette pin, suppress dependency
  checks, or treat the recorded FastAPI distribution as the checkout before
  checking its package metadata.
- What would change this decision — Applicable terms and case metadata
  that establish the intended role of the FastAPI distribution, or evidence
  of a valid historical lock and compatible build toolchain.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Legacy harness artifact sources

- Date — 29 November 2026
- Decision — Resolve the pinned Python 3.8.3 instrumentation stack using
  the existing interpreter base and PyPI's public index and wheel host
  (`pypi.org` and `files.pythonhosted.org`) during the image build step.
  Verify the `pip==25.0.1` bootstrap wheel against PyPI's published
  SHA-256. Export the resolved wheels, hash-lock the installation, and
  test the harness on a synthetic fixture through SandboxRunner. Prepare
  case dependency availability evidence from the pinned requests without
  loading case source, patches, or tests.
- Evidence — FastAPI bug 4's dependency metadata requests pytest 5.4.3,
  pytest-cov 2.9.0, and coverage 5.1. PyPI documents Python 3.8 support for
  the pinned resolver. At least one case pin, python-multipart 0.0.5,
  has a source distribution on PyPI and no wheel on its release page.
  [Resolver and wheel hash](https://pypi.org/project/pip/25.0.1/#files) ·
  [Source-only case dependency](https://pypi.org/project/python-multipart/0.0.5/#files)
- Alternatives considered — Reuse the toy harness versions, replace legacy
  pins, or let the resolver build source distributions during downloads.
- What would change this decision — A reviewed, reproducible offline
  source-wheel procedure or a recorded deviation backed by compatibility
  evidence.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Benchmark dataset terms

- Date — 29 November 2026
- Decision — Keep BugsInPy as the pinned candidate and restrict work to private
  local preparation. Keep real-case execution pending a documented rights
  basis. Use only manifests, hashes, and approved retrieval instructions in
  the real-case reproducibility package pending applicable redistribution terms.
- Evidence — The pinned BugsInPy tree and README search found no dataset
  licence evidence, and its upstream licence issue remains open. The PyBugHive
  Zenodo version 1 part 1 deposit lists CC BY 4.0. Terms for the version 2
  deposit and the separate GitHub dataset/API remain unverified. Published
  paper terms apply to the papers. The PyBugHive project list does not cover
  the pinned FastAPI pilot. [BugsInPy licence issue](https://github.com/soarsmu/BugsInPy/issues/94) · [PyBugHive v1 deposit](https://zenodo.org/records/8339477) · [PyBugHive v2 deposit](https://zenodo.org/records/12800595) · [PyBugHive project list](https://pybughive.github.io/details.html)
- Alternatives considered — Substitute PyBugHive for P1, or proceed on an
  assumption about rights for private research.
- What would change this decision — Written terms that cover the pinned
  dataset and relevant bundled material, or an authorized replacement pilot
  and dataset with applicable documented terms.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Working brief and pinned inventory

- Date — 29 November 2026
- Decision — Adopt the substitute brief and the pinned BugsInPy inventory as
  the working plan. Keep the existing primary and reserve queues and the
  draft gate thresholds. Use FastAPI bug 4 as the designated P1 candidate and
  retain ascending case order for the gate sample.
- Evidence — MASTER-FULL.md names that pilot and instructs retaining the
  gate rules. The inventory records the exact BugsInPy commit and the two
  ordered queues. The toy results supply no real-case evidence for changing
  a gate threshold. [Master plan](../MASTER-FULL.md) · [Inventory](case-inventory.md)
- Alternatives considered — Substitute another first case or change the
  thresholds based on toy results.
- What would change this decision — An owner override or prospectively
  documented evidence that the pinned inventory or gate plan needs revision.
- Owner confirmation or override — Pending.

## AGENT-DECIDED Python 3.8.3 interpreter base

- Date — 29 November 2026
- Decision — Use the Docker Official Image at
  `docker.io/library/python:3.8.3-slim` for the Linux amd64 interpreter base,
  after resolving and recording its platform-specific digest. Approve Docker
  Hub's official registry, authentication endpoint and image blob delivery for
  that image only, within the build step. Disable networking for Dockerfile
  instructions. Install case-specific dependencies in a separate image after
  the source and its artifact lock are approved.
- Evidence — The inventory specifies Python 3.8.3. Local image inspection
  identified the existing toy image and no local legacy base. Docker Hub lists
  the exact patch-version tag. The public layer page inspected describes the
  arm64 variant, so the Linux amd64 digest must be resolved independently.
  [Case inventory](case-inventory.md) · [Official image evidence](https://hub.docker.com/layers/library/python/3.8.3-slim/images/sha256-47322f8e4b1f0a9a7fbe208f3f5bf51116d69d43314e983c1c1963a5c7873aaa)
- Alternatives considered — Reuse the Python 3.11 toy image, treat a mutable
  tag as a pin, or install the legacy case dependencies during this base build.
- What would change this decision — A verified local image with the exact
  Python version, a change to the approved case inventory, or an unavailable
  official manifest for the target platform.
- Owner confirmation or override — Pending.

## Delivery freeze

- Date — 29 November 2026
- Decision — Freeze the toy implementation and existing mutation checks for delivery.
- Evidence — `bash scripts/verify_all.sh` on `a25b264b9c7dea006c4291fd38e69ed4595b6b27` ended in `VERIFIED`. The default suite had 317 passes, the live Docker suite had 4 passes, and 103 mutation checks caught their target failures. These counts match the prior progress report.
- Alternatives considered — Continue the remaining Phase 0 mutation inventory during delivery.
- What would change this decision — A defect found during delivery verification. The demo's own regression tests are delivery checks.

Date: 27 Nov 2026
Decision: accept manifest step 1
Evidence: 111 tests pass; red run before code; sabotaging the duplicate-id check failed 1 test; sabotaging the bool check failed 6 tests
Alternatives considered: accept on agent summary alone
What would change this decision: a later step finds a schema hole

## Toy prototype decisions

### Runtime and environment

- Date — 27 November 2026
- Decision — Use the local Python 3.11 Docker image and record its exact image ID and the SHA-256 of the Python dependency pins. Apply the fixed 4 GiB limit throughout. Record OOM as suite unstable with the precise runner status in the log.
- Evidence — TDD §§7–8 specify isolation and the existing manifest has no OOM exclusion reason. The user requested a fixed limit and a local python:3.11-slim build.
- Alternatives considered — Increase the memory limit for a retry or add a manifest reason. Record the mutable Docker tag alone.
- What would change this decision — An approved revision to the resource limit or manifest. A pinned base digest and OS package snapshot would make image rebuilds more reproducible.

### Fixed-side features and record formats

- Date — 27 November 2026
- Decision — Map changed lines in fixed-file coordinates. Anchor deletion-only hunks to a surviving hunk line when possible. Use local static imports and report unsupported binary or rename-only patches. Use strictly validated JSONL, with unique compound keys and nullable pre-rank labels. Record a null plan hash for the unfrozen toy run.
- Evidence — Coverage is collected on the fixed revision. The toy changes use textual diffs, and the user limited runtime to the standard library apart from optional statistics packages.
- Alternatives considered — Infer lines from the buggy tree, add a Parquet dependency, or assign a plan hash before a plan exists.
- What would change this decision — A real-case patch format that requires wider Git support, an approved schema, or an authorized frozen plan.

### Test identity and baselines

- Date — 27 November 2026
- Decision — Use exact pytest node IDs, including parameter suffixes. Classify three passes as stable, mixed outcomes or presence as flaky, and consistent non-passing observations as baseline-failing. Sum setup, call, and teardown duration during the fixed coverage run. Use byte-identical test modules as conservative Setting A provenance and overlay fixed test modules when evaluating Setting B.
- Evidence — The TDD excludes unstable tests and includes all stable fixed tests in Setting B. A full reverse patch can remove a newly added test module.
- Alternatives considered — Treat unchanged test names as sufficient, use suite-wide times, or omit newly added tests after reversal.
- What would change this decision — Evidence of shared helpers, fixture changes, co-located code and tests, or a specified finer-grained provenance or timing policy.

### Baselines and leakage

- Date — 27 November 2026
- Decision — Give changed-file one point for a test-module name match and one for a transitive static import match. Derive random seeds by case and setting, and save all 1,000 permutations before changed execution. Hash saved features and rankings and verify them before collecting outcomes.
- Evidence — TDD §6.2 specifies the signals, random sample count and tie-breakers. The Workflow requires saved rankings before changed outcomes.
- Alternatives considered — Give path and import signals different weights, store only one random order, or gate by execution order alone.
- What would change this decision — Evidence that fixed-state import resolution misses a documented signal or an approved comparison design calls for different scores.

### Toy evaluation

- Date — 27 November 2026
- Decision — Use K = 3 and a 0.01 second budget for this toy run. Apply the four user-supplied provisional definitions. Report undefined metrics for a setting with zero positives and exclude a case with zero Setting B positives under no failing test. Use a two-sided 95% percentile interval from 10,000 case resamples. Use two-sided paired Wilcoxon with midranks, omit zero differences, and report p = 1 when all paired differences are zero. Use the exact conditional sign distribution through 50 nonzero pairs and a continuity-corrected normal approximation above that.
- Evidence — The TDD defines single-fault APFD, bootstrap sample count and the paired comparison. No authorized brief definitions or cutoff values were available. uv and the package network were blocked.
- Alternatives considered — Treat no positives as zero recall, bootstrap individual tests, or defer the statistics entirely for SciPy.
- What would change this decision — Approved real-case metric definitions and cutoffs or successful validation against the locked statistics environment.

### Verification in this session

- Date — 27 November 2026
- Decision — Run portable host tests with bundled Python 3.12 and cached pytest. Exercise benchmark orchestration with scripted observations and generate actual toy Git commit pairs with Git. Preserve the live Docker checks as a separate marked suite.
- Evidence — WSL startup, Docker CLI, package resolution and Git staging are blocked as described in BLOCKERS.md.
- Alternatives considered — Treat simulated observations as a measured benchmark or attempt to loosen the environment restrictions.
- What would change this decision — A workspace with runnable Ubuntu, uv and Docker, the local image, and Git write access.

### WSL sandbox review

- Date — 27 November 2026
- Decision — Use uncompressed one-file Docker logging and Docker container state for startup and exit classification. Isolate the Docker client configuration and allow the default local socket or an explicit Unix DOCKER_HOST. Disable nested binds and reject special files before mounting the checkout.
- Evidence — The WSL review reproduced a Docker 29.1.3 startup failure and identified how client proxy settings and nested binds can cross the intended boundary.
- Alternatives considered — Inherit client settings and blank individual proxy variables. Depend on kernel-specific recursive read-only behavior.
- What would change this decision — An authorized local deployment requiring additional context or mount support, with separate isolation tests.
- Sources — [Logging options](https://docs.docker.com/engine/logging/drivers/local/) · [Proxy configuration](https://docs.docker.com/engine/cli/proxy/) · [Recursive binds](https://docs.docker.com/engine/storage/bind-mounts/#recursive-mounts)

### Review corrections to evaluation and sequencing

- Date — 27 November 2026
- Decision — Retain rational APFD values through the random mean and paired Wilcoxon. Keep zero-positive rows visible even when the case has the no failing test exclusion. Check both saved ranking sets, their location, run and case identities, and their full orderings before revealing outcomes.
- Evidence — The review found mathematically equal APFD differences assigned different Wilcoxon ranks, missing score rows for a zero-positive case, and incomplete ranking receipts accepted by the guard.
- Alternatives considered — Round float differences to a chosen precision. Report zero-positive cases only in the manifest. Check a single completion marker before revealing outcomes.
- What would change this decision — An approved scoring design with continuous inputs or an artifact schema that provides equivalent provenance checks.
- Source — [SciPy Wilcoxon documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wilcoxon.html)

### Receipt paths, coverage ties and metric definition

- Date — 27 November 2026
- Decision — Resolve the supplied receipt directory in both save and reveal. Follow the requested TDD duration-then-ID rule for coverage ranks. Keep Recall@K provisional.
- Evidence — Lexically different paths can resolve to the same ranking directory. The TDD gives a coverage-specific tie-break, while the PRD gives a general ID-only rule. The project brief is needed to confirm its final Recall@K definition.
- Alternatives considered — Require the caller to canonicalize paths, apply the PRD's general tie-break to coverage, or freeze the provisional metric definition.
- What would change this decision — An approved change to the coverage contract or a supplied brief and authorization to adopt its metric definition.

### Approved Step 1 manifest validation

- Date — 27 November 2026
- Decision — Require true reverse-patch success for accepted cases. Reject repeated JSON keys and case IDs while scanning the manifest, with line-numbered errors for reads and appends.
- Evidence — The review found three malformed record types accepted by the previous reader. The user approved rejecting each type after finding no saved case manifests in this checkout. The append fixture now records the failed patch as an exclusion.
- Alternatives considered — Permit contradictory historical records or silently recover duplicates.
- What would change this decision — Evidence of an external manifest that needs a separately approved repair procedure.

### Phase 0 review of the accepted manifest

- Date — 27 November 2026
- Decision — Keep commit `8193b1b`. Its parent, `4f90072`, records the Step 1 acceptance.
- Evidence — Before implementation, the user explicitly approved requiring a successful reverse patch for accepted cases, rejecting repeated JSON keys and saved case IDs, and updating the append fixture. The commit rejects accepted `False` and invalid stored rows that previously passed. It preserves support for valid excluded cases, field order, and the shared and exclusive locks. The append fixture now records the failed patch as an exclusion.
- Alternatives considered — Revert the approved checks and restore the earlier acceptance of malformed records.
- What would change this decision — A demonstrated acceptance widening or an approved compatibility rule for an external manifest.

### Phase 0 sandbox resource limits

- Date — 27 November 2026
- Decision — Keep the toy checkout in a private read-only snapshot. Cap the snapshot and in-container scratch at 64 MiB each, with separate entry limits. Cap each Docker client invocation at 2 MiB of combined capture and each direction of artifact transfer at 1 MiB per run.
- Evidence — The previous runner exposed host scratch directly and read Docker output without a bound. A live check showed Docker's copy command could not read a tmpfs file. The runner now collects validated files while scratch is still mounted. The budgets fit the toy coverage and test artifacts.
- Alternatives considered — Keep a writable host bind and poll its size. That would leave disk use unbounded between polls.
- What would change this decision — A measured requirement for larger toy cases or an approved real-case resource budget.

### Initial Phase 1 stored coverage and tie-breaking

- Date — 27 November 2026
- Decision — Load the saved toy case's `tests.jsonl` and coverage export directly. Require the case Git directory's fixed `HEAD` to match the requested base commit. Use base-side change coordinates and break score ties by test ID for the rank command.
- Evidence — The completed toy run already contains the fixed coverage contexts and a duration for every test. Its case Git directory pins the fixed revision. TASK2.md specifies ID tie-breaking for the command. The benchmark retains its duration-then-ID coverage ordering.
- Alternatives considered — Read the case manifest for provenance, use the current worktree as source, or collect new coverage during ranking.
- What would change this decision — A stored coverage format with explicit revision provenance or an approved scope for a general-purpose rank data adapter.

### Phase 1 collection-time provenance

- Date — 27 November 2026
- Decision — Publish a versioned `rank-inputs.json` with the collected fixed commit and hashes of the coverage export and test history before changed tests run. Use those recorded values to validate rank requests.
- Evidence — Moving the saved case's Git HEAD allowed the original implementation to accept unchanged coverage for the wrong base. The older coverage and test history files contain no collection revision or digest binding.
- Alternatives considered — Infer the base from the current Git ref, read case manifests that also describe changed outcomes, or attach provenance to older runs after collection.
- What would change this decision — A producer-supplied provenance format with equivalent revision and content binding. The checks rely on the benchmark producer and a trusted local archive.

### Phase 2 report export provenance

- Date — 27 November 2026
- Decision — Give each report export a new ID, record the source run ID, and reuse the completed benchmark's saved report and run record. Label the fixed coverage commit as base and the buggy commit targeted by the reverse patch as head.
- Evidence — The toy archive records both case commits, the MergeLens revision, the metrics, and confidence intervals. Rendering that data is enough to produce both report formats.
- Alternatives considered — Overwrite the original benchmark report or rerun the benchmark for each export.
- What would change this decision — A versioned report source for other datasets with its own commit and metric provenance requirements.

### Phase 3 host preflight thresholds

- Date — 27 November 2026
- Decision — Require a reachable local Docker daemon, at least 2 usable CPUs on both sides, 6 GiB of host RAM and 4 GiB for the daemon. Require 5 GiB free on the repository filesystem, 10 GiB free on Docker's data root, and an installed CPython 3.12 or newer listed by uv offline. Report inaccessible daemon storage as unknown and return NOT READY. Probe one IPv4 TCP connection to `1.1.1.1:443` with a three-second timeout.
- Evidence — The runner limits a case to 2 CPUs and 4 GiB of memory. The host RAM floor adds 2 GiB for the OS and tools. The repository floor provides space for checkouts and archived attempts. The larger Docker floor provides headroom for image layers and build caches. Both free-space checks are screening floors and can refer to the same filesystem. The toy archive used 12.80 MiB for 12 cases. The project's Python minimum is 3.12. The TCP probe uses a numeric address to avoid DNS lookups and measures one route without fetching content.
- Alternatives considered — Infer daemon capacity from host totals or assume inaccessible Docker storage has sufficient free space.
- What would change this decision — Measured image, checkout and scratch costs in an approved pilot, or an approved network policy that uses a different probe endpoint.

### Phase 3 install timebox and adapter evidence

- Date — 27 November 2026
- Decision — Plan a 15-minute per-case dependency install cap for the pilot and retain the separate 30-minute sandbox case cap. Use the existing exclusion schema and preserve logs. Build the manifest row from observed outcomes and return the existing fix patch for reverse application.
- Evidence — The Workflow caps the gate at day 21. Ten capped installs would consume at most 2.5 hours of elapsed install time. The toy run took about 8.32 seconds per case with a prebuilt image and gives no install timing. The accepted manifest schema requires a successful reverse patch and observed counts for accepted cases.
- Alternatives considered — Set one unlimited install window or create placeholder accepted rows before reproduction.
- What would change this decision — Measured real-case install costs or an approved manifest schema for unattempted cases.
