MergeLens Architecture




  MergeLens Architecture
  Version 1.0. 27 November 2026. Companion to the PRD and the Technical Design
  Document.


  1. Overview
  MergeLens is a local pipeline with two entry points that share the same libraries. The
  benchmark pipeline reproduces bug cases and evaluates rankers. The rank command
  applies a ranker to a real Git diff. The runner is the only component that executes project
  code, and it does so inside a container.


  2. System diagram
                           +--------------------+
                           |     CLI (Typer)     |
                           +---------+----------+
                                      |
                       +-------------+--------------+
                       |                              |
                bench commands                  rank command
                       |                              |
              +-------v----------------------------v-------+
              |              Orchestrator (plain Python)       |
              +--+-----------+-----------+-----------+-----+
                  |            |           |             |
           +-----v----+ +----v-----+ +---v------+ +--v--------+
           | Repo and | | Feature | | Rankers | | Report          |
           | diff      | | pipeline | | (4 types)| | writer       |
           | analysis | |            | |          | |             |
           +-----+----+ +----+-----+ +---+------+ +--+--------+
                  |            |           |             |
                  +-----------+-----+-----+-----------+
                                     |
                           +--------v---------+        +--------------------+
                           | Runner            +----->| Docker sandbox       |
                           | (allowlist)       |       | pinned Python       |
                           +--------+---------+        | no network          |
                                     |                  +--------------------+
                           +--------v---------+




                                                                                          Page 1 of 6
MergeLens Architecture




                           | Artifact store |
                           | manifests, logs,|
                           | features, runs |
                           +------------------+


  Read it top down. Commands enter through the CLI. The orchestrator calls the libraries.
  Anything that runs project code goes through the runner. Everything is written to files in
  the artifact store.



  3. Components

     Component           Responsibility                Reads                   Writes

     CLI                 Parse commands and            User input              Calls to the
                         options                                               orchestrator

     Orchestrator        Run stages in order and       Manifest, frozen plan   RunRecord
                         record run metadata

     Repo and diff       Parse diffs, changed files    Git repository          Change
     analysis            and functions, import links                           description

     Feature pipeline    Build per-test features       Change description,     Feature table
                         from ranking-time data only   coverage, history

     Rankers             Random, changed-file,         Feature table or        Ranked lists with
                         coverage-based, logistic      change description      reasons
                         regression

     Runner              Execute tests and coverage    Case record, image      Test results, logs
                         in containers

     Evaluation kit      Metrics, confidence           Ranked lists, labels    Result tables
                         intervals, paired tests

     Report writer       Markdown and JSON             Results, run            Reports
                         outputs                       metadata

     Artifact store      Append-only files on disk     Everything above        Everything
                                                                               above




                                                                                               Page 2 of 6
MergeLens Architecture




  3.1 Layer boundaries

     Rule                                                Why

     Rankers never read test outcomes from the           Prevents label leakage
     changed state

     Only the runner starts containers                   Single place to enforce limits

     Libraries never print or prompt                     Keeps the CLI and the later agent layer
                                                         interchangeable

     Artifacts are append-only                           Results stay reproducible




  4. Trust boundaries

     Zone                Contents                               Trust

     Host                MergeLens code, manifests,             Trusted
                         results

     Container           Project code, tests, mutants,          Untrusted. No network, limited
                         dependencies                           resources, non-root

     External            Optional language model for the        Untrusted output. Treated as data,
     services            agent layer                            never as commands


  The container returns only files the host copies out. The container never receives tokens
  or host environment variables.


  5. Data flow

  Benchmark run
     1. The CLI loads the case list and the frozen analysis plan.
     2. The runner builds the pinned environment and runs the fixed revision three times.
     3. The diff analysis step reads the reverse patch and produces the change description.
     4. The feature pipeline joins coverage and durations from the fixed revision with the
        change description.



                                                                                                     Page 3 of 6
MergeLens Architecture




     5. Each ranker orders the tests. The ordering is saved before any outcome is read.
     6. The runner applies the reverse patch and runs the stable tests to produce labels.
     7. The evaluation kit scores each ordering against the labels.
     8. The report writer produces the tables and the Markdown report.


  Rank command
     1. The CLI receives a repository, a base revision and a head revision.
     2. Diff analysis describes the change.
     3. The feature pipeline builds features from coverage and history already stored for the
        repository.
     4. The chosen ranker orders the tests and attaches reasons.
     5. The report writer prints the ordered list. No test is skipped or marked safe.


  6. Technology stack

     Layer                Technology

     CLI                  Typer

     Git access           git through subprocess, GitPython where
                          convenient

     Code analysis        Python ast module, import graph built in code

     Coverage             coverage.py, pytest-cov with per-test contexts

     Data                 pandas, Parquet, JSONL

     ML and statistics    scikit-learn, SciPy

     Execution            Docker, pytest, uv

     Testing              pytest, Hypothesis

     Agent layer, later   LangGraph with a replaceable model adapter




                                                                                            Page 4 of 6
MergeLens Architecture




  7. Agent layer position
  The agent layer sits above the orchestrator and calls the same library functions through
  an allowlist. It can read, explain and run approved tests. It cannot edit files, change a
  ranking or approve a merge.

           Change Analyst        Test Verifier
                |                      |
           read-only tools       runner tool (allowlist)
                |                      |
                +----------+-----------+
                           |
                    Orchestrator and libraries


  Build this only after the benchmark has results.


  8. Quality attributes and trade-offs

     Attribute           Choice                                    Cost accepted

     Reproducibility     Pinned environments, append-only files,   Slower setup and larger
                         fixed seeds                               disk use

     Simplicity          No server and no database                 Limited to one machine

     Explainability      Logistic regression first                 Lower ceiling on accuracy

     Isolation           Docker for all project code               Startup time per case

     Scope control       One language, one runner                  Narrow applicability




  9. Extension points
         New ranker. Implement the Ranker interface and register the name.
         New dataset. Add an adapter that produces CaseRecords and the reverse patch.
         New test runner or language. Not planned. It would need a new runner and analysis
         layer.




                                                                                             Page 5 of 6
MergeLens Architecture




  10. Deployment
  Local only, on Linux or macOS with Docker. No cloud service, no hosted dashboard and no
  paid dependency. A cloud runner or a hosted model would be a separate decision with its
  own budget.




                                                                                     Page 6 of 6
