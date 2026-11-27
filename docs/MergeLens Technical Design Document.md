MergeLens Technical Design Document




  MergeLens Technical Design Document
  Version 1.0. 27 November 2026. Covers PRD requirements FR1 to FR10. The agent layer
  (FR11) is outlined only.


  1. Design summary
  MergeLens is a local, file-based Python pipeline with a command-line front end. Project
  code and tests run only inside Docker containers. Every stage reads and writes plain files,
  so any result can be re-derived and diffed. The ML ranker is a small logistic regression
  because explanation and honest comparison matter more than accuracy.


  2. Key design decisions

     Decision                    Choice                          Reason                  Revisit if

     Tool language               Python 3.11 or newer on         Same ecosystem as       Never planned
                                 the host                        the data and the ML
                                                                 libraries

     Case                        Pinned older Python per         Historical cases need   Install failures
     environments                project, inside Docker,         historical              dominate the gate
                                 managed with uv                 dependencies

     Interface                   CLI built with Typer, library   Simple to test and to   A UI is requested
                                 functions underneath            reproduce

     Storage                     JSONL manifests, Parquet        Diffable and            Row counts
                                 feature tables, plain-text      reproducible, no        outgrow memory
                                 logs                            server

     Coverage                    coverage.py through             Gives test-to-line      Collection cost is
                                 pytest-cov per-test             links without extra     too high
                                 contexts, collected on the      tooling
                                 fixed revision

     Diff analysis               git diff plus Python AST to     Enough for the first    Cross-file symbol
                                 map changed lines to            release                 resolution is
                                 functions                                               needed




                                                                                                         Page 1 of 7
MergeLens Technical Design Document




     Decision                    Choice                       Reason                  Revisit if

     ML model                    scikit-learn                 Interpretable, works    Enough data
                                 LogisticRegression with      with few positives      justifies trees or
                                 standardised features and                            ranking models
                                 balanced class weights

     Orchestration               Plain pipeline stages that   Easy to debug and       The agent layer
                                 hand off through files       rerun                   needs shared
                                                                                      state




  3. Repository layout
     mergelens/
       cli/                           Typer commands
       bench/                         dataset adapters, manifest, reproduction, labelling
       analysis/                      diff parsing, AST symbols, import graph
       features/                      feature extraction, leakage guards
       rankers/                       random, changed_file, coverage, logreg
       runner/                        Docker and pytest execution, allowlist
       mutation/                      mutant generation, filtering, labelling
       evalkit/                       metrics, bootstrap, paired tests
       report/                        Markdown and JSON writers
       agents/                        later, FR11 only
     tests/                           unit, property, leakage, integration, sandbox
     bench_data/                      manifests and raw results, append-only




  4. Data model

     Record                     Fields

     CaseRecord                 case_id, source, source_revision, project,
                                fixed_commit, buggy_commit, python_version,
                                lockfile_hash, image_digest,
                                reverse_patch_applies, stable_count, flaky_count,
                                baseline_failing_count, preexisting_count, status,
                                exclusion_reason




                                                                                                        Page 2 of 7
MergeLens Technical Design Document




     Record                     Fields

     TestRecord                 case_id, test_id, file, duration_s, stable, preexisting,
                                flaky

     FeatureRow                 case_id, setting, test_id, feature columns, label

     RankingResult              run_id, case_id, ranker, ordered test_ids, scores,
                                reasons

     RunRecord                  run_id, git commit of MergeLens, frozen plan hash,
                                seeds, start and end time


  Allowed exclusion reasons: install failed, patch did not apply, no failing test, suite unstable,
  timeout.


  5. Interfaces

     Command                              Purpose                                          Key options

     mergelens bench                      Fetch dataset metadata and build the             project, case ids
     prepare                              case list

     mergelens bench                      Build the environment and run the                case id
     reproduce                            reverse-patch protocol

     mergelens bench label                Extract labels for Settings A and B              case id

     mergelens bench run                  Run rankers on accepted cases                    rankers, settings

     mergelens bench eval                 Compute metrics and statistics                   run id, output folder

     mergelens rank                       Rank tests for a diff                            repo, base, head,
                                                                                           format

     mergelens report                     Write the Markdown and JSON report               run id


  Every ranker implements one interface so new methods plug in without changes
  elsewhere.




                                                                                                               Page 3 of 7
MergeLens Technical Design Document




     class Ranker:
         name: str
         def fit(self, rows) -> None          # no-op for heuristics
         def rank(self, change, tests) -> list of (test_id, score, reasons)




  6. Algorithms

  6.1 Reverse-patch labelling
     1. Check out the fixed revision in its pinned container.
     2. Run the full suite three times. Stable tests pass every time. Others are flaky or
        baseline-failing and are excluded from labels.
     3. Collect per-test coverage and durations on the fixed revision.
     4. Apply the reverse of the fix patch. Record failure if it does not apply.
     5. Run the stable tests. Failing tests are positive labels.
     6. Setting A keeps tests that existed at the buggy revision and are unchanged. Setting B
         keeps all stable tests.


  6.2 Rankers
         Random. Mean over 1,000 shuffles with a fixed seed.
         Changed-file. Score by path and import match with changed modules. Ties by
         identifier.
         Coverage-based. Score by the number of changed lines the test executed on the
         fixed revision. Ties by duration, then identifier.
         Logistic. Features come from the PRD feature groups. The explanation lists the three
         largest coefficient times standardised value terms.


  6.3 Mutation pipeline
  Generate mutants with a Python mutation tool, keep those killed by at least one stable
  pre-existing test, remove duplicates on the same line, and sample stratified by module.
  Every row carries the synthetic flag.




                                                                                            Page 4 of 7
MergeLens Technical Design Document




  6.4 Metrics
  Each case has one fault, the reintroduced bug. With n ranked tests and TF the position of
  the first positive test, APFD per case is:

     APFD = 1 - \frac{TF}{n} + \frac{1}{2n}


  Recall@K, recall at time budget, time to first failure and missed-failure rate follow the
  definitions in the project brief. Confidence intervals use 10,000 bootstrap resamples over
  cases. Method comparisons use the paired Wilcoxon signed-rank test.


  7. Runner and sandbox

     Control                          Default                            Note

     CPU limit                        2 cores                            Tune in the gate

     Memory limit                     4 GB                               Tune in the gate

     Wall-clock                       30 minutes per case                A timeout is an exclusion reason
     timeout

     Network                          None                               Dependencies are installed during
                                                                         the image build step only

     Filesystem                       Repository mounted read-only       Results copied out by the host
                                      except a scratch directory

     User                             Non-root

     Environment                      No host variables, no tokens

     Commands                         pytest, coverage, python -m, git   Everything else refused


  These defaults are starting points, not validated values.


  8. Reproducibility
         Record the image digest and lockfile hash for every case.
         Fix every random seed and store it in the RunRecord.
         Hash the frozen analysis plan and store the hash with each run.
         Treat results as append-only. A rerun makes a new run id.


                                                                                                            Page 5 of 7
MergeLens Technical Design Document




  9. Testing strategy
  Write tests first for the evaluation code. Metrics are easy to get subtly wrong, and a
  wrong metric silently invalidates everything.


     Level                 What it checks                                Notes

     Unit                  Diff parsing, symbol mapping, metric          Written before the code
                           formulas on hand-computed examples,
                           tie-breaking

     Property              Every ranking is a permutation of the         Hypothesis library
                           input tests. Same input gives the same
                           output

     Leakage               Features are identical when the post-         Fails the build if any feature reads
                           change results folder is missing or           outcome data
                           unreadable

     Integration           A toy repository with one known               Runs in continuous integration
                           regression reproduces the expected
                           labels end to end

     Sandbox               Container cannot reach the network,           Local only
                           is killed on timeout, is stopped at the
                           memory limit

     Golden                Report output matches a stored                Update deliberately
                           snapshot


  Continuous integration runs unit, property, leakage and the toy integration test. Heavy
  benchmark runs stay local.


  10. Failure modes

     Failure                                Detection                       Handling

     Environment will not                   Non-zero exit in the build      Exclude with reason, move on
     install                                step

     Reverse patch does not                 Git apply error                 Exclude with reason
     apply



                                                                                                            Page 6 of 7
MergeLens Technical Design Document




     Failure                          Detection                  Handling

     Flaky tests                      Different results across   Exclude those tests from labels,
                                      the three runs             report the count

     No failing test after the        Empty label set            Record as a case with no positive
     reverse patch                                               label in that setting

     Coverage collection too          Timer against the per-     Exclude the case, record the
     slow                             case budget                cost

     Out of memory                    Container exit status      Retry once with a higher limit,
                                                                 then exclude




  11. Performance and cost
  Coverage collection cost per project is measured in the gate and sets the per-case
  budget. Everything runs locally at zero incremental cost. The overhead target of 10
  percent of suite time applies to ranking only, not to coverage collection.


  12. Build order and open questions
  Build order: manifest and schema, then sandbox runner, then reverse-patch reproduction,
  then labelling, then baselines, then evaluation code, then mutation pipeline, then ML
  ranker, then CLI and report.

  Open technical questions

     1. Which mutation tool supports the Python versions the cases need?
     2. Can coverage be collected once on the fixed revision and reused, or does each case
        need its own run?
     3. How should changes in test files be handled when the reverse patch touches only
         source files?




                                                                                                   Page 7 of 7
