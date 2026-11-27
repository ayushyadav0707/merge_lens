MergeLens PRD




  MergeLens PRD
  Product requirements. Version 1.0. 27 November 2026. Status: provisional until the 21-day
  feasibility gate passes.


  1. Product summary
  MergeLens ranks the tests of a Python repository by how likely each one is to expose a
  regression in a given code change, explains each ranking with evidence, and ships with a
  reproducible benchmark that measures how well the ranking works. It is a research and
  portfolio product built by one person. It is not a commercial service.

  Problem. Large pytest suites give slow feedback. After a change, a developer wants the
  most informative tests first and wants to know why they were chosen.

  Status. All requirements below are provisional. The gate decides whether the ML ranker
  (FR6) stays in scope. Everything else is needed in every outcome.


  2. Users and use cases

    Persona                     Need                           Success looks like

    Python developer with a     Faster first signal after a    Failing tests appear early in the
    slow pytest suite           change                         ranked order, with reasons

    Reviewer of the portfolio   Check the claims               Clone, run one command per
    project                     independently                  stage, reproduce the headline
                                                               numbers

    The builder, acting as      Learn whether ML beats         Fair comparison with honest
    researcher                  simple baselines               negative results


  Primary use case. Rank the existing tests of a repository for a Git diff and print the top
  tests with reasons.

  Secondary use case. Run the benchmark and regenerate the evaluation report.


  3. Goals and non-goals
  Goals



                                                                                             Page 1 of 6
MergeLens PRD




         A reproducible benchmark of test-ranking methods on real Python regression cases
         and on labelled mutation-seeded cases.
         A fair comparison of random, changed-file, coverage-based and ML ranking.
         Rankings that explain themselves using only information available before the change
         runs.
         Zero incremental spend.

  Non-goals

         SaaS hosting, dashboards, billing or multi-tenant features.
         Automatic test skipping, merge approval or any claim that a change is safe.
         Code repair, commits or pull requests.
         Languages other than Python and runners other than pytest.
         Database migration analysis and API-contract analysis.


  4. Functional requirements

    ID          Requirement                     Priority           Acceptance criteria

    FR1         Rank command: repository        P0                 Every collected test appears
                path, base and head revisions                      exactly once. Identical input
                in, ordered test list out                          gives identical output

    FR2         Evidence per test: coverage     P0                 Each ranked test shows at
                overlap, path match, model                         least one reason. No reason
                score contributions                                uses data unavailable at
                                                                   ranking time

    FR3         Case reproduction using the     P0                 One manifest row per case
                reverse-patch protocol, with                       with status and exclusion
                labels recorded                                    reason

    FR4         Manifest of accepted and        P0                 Schema validates. Every
                excluded cases in a machine-                       exclusion uses an allowed
                readable format                                    reason

    FR5         Baseline rankers: random,       P0                 All three run on every
                changed-file, coverage-based                       accepted case




                                                                                               Page 2 of 6
MergeLens PRD




    ID          Requirement                       Priority              Acceptance criteria

    FR6         Logistic regression ranker        P1, conditional on    Trained and scored under
                with documented features          the gate              the frozen analysis plan.
                                                                        Leakage test passes

    FR7         Evaluation: Recall@K, recall at   P0                    Results reported per setting
                time budget, APFD, time to                              and per project
                first failure, missed-failure
                rate, overhead, confidence
                intervals

    FR8         Sandboxed runner with             P0                    Tests run with CPU, memory
                resource limits and a                                   and time limits and no
                command allowlist                                       network access

    FR9         Mutation setting M: generate,     P1                    Mutant results are labelled
                filter and label mutants                                synthetic in every output

    FR10        Report in Markdown and            P0                    Report names exact
                JSON: commits analysed,                                 commits and the evaluation
                ranking, reasons, limitations                           setting

    FR11        Agent layer: Change Analyst       P2, after the         Agents never bypass the
                and Test Verifier using           benchmark works       sandbox and cannot edit
                allowlisted tools                                       files




  5. Non-functional requirements

    Area                   Requirement

    Reproducibility        Pinned environments, exact commit hashes, fixed
                           random seeds, one documented command per
                           stage

    Determinism            Ties between equal scores break by test identifier,
                           so reruns match

    Safety                 Untrusted code runs only in containers. No secrets
                           in the environment. Rankings are advisory only




                                                                                                    Page 3 of 6
MergeLens PRD




    Area               Requirement

    Performance        Ranking overhead under 10 percent of the
                       repository's full-suite runtime. This is a target to
                       validate in the gate, not a promise

    Cost               Zero incremental spend for the benchmark and CLI

    Portability        Linux or macOS with Docker. Works offline after
                       setup

    Transparency       Every report lists exact commits, the evaluation
                       setting and known limitations




  6. Success metrics

    Metric                  Target                                   Basis

    Gate sample             10 or more reproduced cases              Gate rule in the project brief
                            across 2 or more projects

    Final sample            50 or more accepted cases across         Needed for per-project results
                            3 or more projects where data            with intervals
                            allows

    Primary research        APFD on Setting A, reported              Frozen analysis plan
    metric                  against all baselines

    Reproducibility         A second person regenerates the          Definition of done
                            headline numbers from a clean
                            clone

    Ranking overhead        Under 10 percent of full-suite time      Provisional target




                                                                                                  Page 4 of 6
MergeLens PRD




  7. Release plan

    Milestone                 Content                             Exit condition

    M0 Gate, 21 days          Dataset inventory, reproduction     Go or no-go memo
                              pilot, label yield, baselines,
                              mutation pilot

    M1 Benchmark core         Manifest, checkout automation,      Reproducible cases with
                              labelling                           documented exclusions

    M2 Baselines and          Three baselines, metrics,           Comparable curves per project
    evaluation                statistics

    M3 Mutation data and      Setting M, logistic regression,     Model report with limits
    ML ranker                 split evaluation

    M4 CLI and report         Rank command, evidence              A stranger can run it on a
                              output                              supported repository

    M5 Expansion and          More projects and cases, rerun,     Public reproducibility package
    final report              publish

    M6 Agent layer,           Two bounded agents                  Agents call known tools only
    optional


  After the gate, expect roughly 10 to 16 weeks. This is a planning range, not a deadline.


  8. Assumptions and dependencies
        BugsInPy and PyBugHive stay available and their licences allow this use. Verify both.
        Docker and uv work on the builder's machine.
        Per-project case counts and test counts in the project brief are unverified until
        measured.


  9. Top risks

    Risk                                       Response

    Few real positive labels in Setting A      Measure yield first. Use Setting M for training




                                                                                                 Page 5 of 6
MergeLens PRD




    Risk                                     Response

    Old environments fail to install         Pin versions, record exclusions, keep PyBugHive
                                             as backup

    Coverage baseline already near           Report it. Change the question as the gate rules
    perfect                                  allow

    Setup eats the schedule                  21-day hard stop




  10. Open questions
     1. What is the real Setting A label yield on Scrapy and FastAPI?
     2. How long does per-test coverage take on each project?
     3. Which third project follows Scrapy and FastAPI?
     4. Does the ML ranker survive the gate?




                                                                                            Page 6 of 6
