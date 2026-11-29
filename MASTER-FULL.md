# MergeLens: complete the whole project autonomously

Read first, in this order: docs/PROGRESS.md (if it exists), docs/SUBMISSION.md, docs/STATUS.md, docs/LIMITATIONS.md, docs/BLOCKERS.md, docs/decision-log.md, docs/substitute-brief.md, docs/case-inventory.md, docs/next-steps-real-cases.md, the four design documents in docs/ (PRD, Architecture, TDD, Workflow; prefer the .pdf when an .md table or formula looks garbled), TASK2.md, TASK3.md. This file overrides everything else except the owner's later messages.

## 1. Goal and definition of done
Deliver the full MergeLens project as the PRD defines it: a Python test-ranking tool with evidence per test, plus a reproducible benchmark on real Python regression cases and on mutation-seeded cases, comparing random, changed-file, coverage-based and logistic-regression rankers, with a final report and a reproducibility package. A negative or null result, fully documented, counts as success. A fabricated or inflated result counts as failure.
Done means: all P0 requirements (FR1 to FR5, FR7, FR8, FR10) work on real cases; FR6 and FR9 are built if the gate verdict allows; FR11 is built after results exist; a clean clone reproduces the headline numbers; every number in every document traces to a command and a run id; scripts/verify_all.sh ends in VERIFIED.

## 2. Current state (do not redo)
Release prototype-v0.1 (commit 4876990) is done and verified on toy data: manifest and schema, sandbox runner, reverse-patch reproduction, coverage collection, labelling for Settings A and B, three baseline rankers, evaluation kit (APFD, bootstrap, Wilcoxon, four PROVISIONAL metrics), rank and report CLIs, preflight, toy adapter, verifier with mutation checks. Real-repository ranking quality is unmeasured. FastAPI bug 4 was skipped before setup. The substitute brief and case inventory are drafts. The BugsInPy licence status is unresolved in the inventory.
The "MergeLens v3.0 project brief" does not exist in this repo. Never look for it or guess its contents. docs/substitute-brief.md replaces it.

## 3. Autonomy protocol
Make every decision yourself and keep going. For each decision that the docs leave open or that was reserved for the owner (brief approval, licence handling, case selection rules, third project, analysis-plan freeze, gate verdict, final metric definitions, ML feature list, scope of mutation and agent work), do this: choose the most conservative option consistent with the PRD, write a record in docs/decision-log.md titled AGENT-DECIDED with date, evidence, alternatives, what would change it, and a line for the owner to confirm or overrule; then continue. If the owner later overrules a record, follow the owner and log the deviation.
Hard stops, no exceptions: any git push; any write outside this repository; any sudo command; any download from a source not named in the substitute brief or in a decision record; a safety or tool block (report the exact text, do not rephrase around it). Anything that needs network, sudo or a manual download that you cannot do: write the exact copy-paste commands to docs/owner-actions.md with the reason, mark the dependent work WAITING-OWNER in docs/PROGRESS.md, and continue with all work that does not depend on it. Stop completely only when nothing is left that can proceed.

## 4. Global rules
- Tests first for every code change: commit failing tests ("Add X tests (failing)"), show red, implement, show green. Small commits whose messages say why. Never change git config, never rewrite history, never edit .gitignore (list the needed change in owner-actions.md).
- Project code runs only through mergelens/runner in the sandbox: no network at run time, 2 CPU, 4 GB memory, wall-clock timeout, non-root, read-only repository mount except bounded scratch, no host env or tokens. Never --privileged, never mount the Docker socket. Network is allowed only for the image BUILD step, only from approved sources.
- Rankers and features never read outcomes from the changed state. Orderings are saved and hashed before any outcome is read. The leakage test must pass before any real result is reported.
- Fixed seeds. Ties break by test identifier. Results are append-only: a rerun makes a new run id.
- Labels: toy results say TOY DATA, real results carry project, case ids, commits and setting, mutation results say SYNTHETIC. Never mix them in one table.
- No cherry-picking: take cases in ascending bug id per project from the pinned inventory. A case leaves the sample only through a recorded exclusion with an allowed reason (install failed, patch did not apply, no failing test, suite unstable, timeout). Never swap a hard case for an easy one.
- No claim without evidence. Report all settings, all projects, all exclusions and all negative results.
- Per-case setup timebox: the value in the substitute brief (default 60 minutes), then exclude. Two failed attempts at the same problem: stop looping, record it in docs/BLOCKERS.md, move to other work.

## 5. Phases (run in order; later phases wait only on what they truly need)

### P0 Foundation
1. Run scripts/verify_all.sh; record the result. Run scripts/preflight.sh; record it.
2. Dataset terms: read the licence or terms of the pinned BugsInPy clone and of PyBugHive. If there is no licence, record that fact, restrict use to private research with no redistribution of dataset content (the reproducibility package then contains only manifests, patches' hashes and scripts that fetch the dataset), and list the maintainer contact in owner-actions.md. AGENT-DECIDED record.
3. Finalise docs/substitute-brief.md and docs/case-inventory.md: pin the BugsInPy commit, set status to AGENT-APPROVED with date, keep the draft gate rules (10 or more reproduced cases across 2 or more projects; at least 6 reproduced cases with a positive label in Setting A for GO) unless evidence in this run justifies a change.
4. Prepare environments: base image per needed Python version, built from approved sources, with image digest and lockfile hash recorded. If the build needs network you lack, write the exact commands to owner-actions.md.

### P1 Pilot case
Reproduce the first inventory case (fastapi bug 4 per the draft) with the per-case procedure in section 6. Record time, disk, failures. An exclusion with a reason is a valid result. Write docs/real-case-<project>-<id>.md.

### P2 Gate sample (21-day clock, counted from the first real case)
Reproduce 5 cases for each of scrapy and fastapi, in ascending id order, until 10 or more are reproduced across 2 or more projects or the clock ends. For each: three baseline runs, per-test coverage and durations, labels for Settings A and B. Measure Setting A label yield per project, coverage collection time per project (PRD open question 2) and whether coverage can be collected once and reused (TDD open question 2). Define and test a rule for reverse patches that touch only source files while tests also changed (TDD open question 3). Run the three baselines and the evaluation kit on every accepted case.
Mutation pilot: choose a mutation tool that supports the Python versions the cases need (TDD open question 1; record candidates and evidence), run it on one case, record yield and cost.

### P3 Analysis-plan freeze (equivalent of day 12)
Write docs/analysis-plan.md: hypotheses, primary metric (APFD on Setting A against all baselines), FINAL definitions of Recall@K, recall at time budget, time to first failure and missed-failure rate (replacing the PROVISIONAL toy definitions, with reasons), cut-offs, exclusion rules, seeds, statistics (10,000 bootstrap resamples over cases, paired Wilcoxon), and what counts as a deviation. Hash it. Store the hash in every later RunRecord. After this point every change goes in a dated deviation log, and no change may depend on an outcome you have seen. Record as AGENT-DECIDED.

### P4 Gate memo and verdict
Write docs/gates/gate-memo.md: counts of reproduced, accepted and excluded cases per project with reasons, install failure rate, time and disk per case, Setting A label yield, baseline curves with intervals, whether the coverage baseline is near perfect (report it and state which question that changes), and the criteria from the brief. Apply the rule mechanically: GO, ADJUST (narrow the question, for example use Setting B as primary, through the deviation log) or STOP/SWITCH. On STOP or SWITCH: stop real-case work, finish P8 with what exists, and write the final report on that basis. On SWITCH, name the replacement project and its evidence, then rerun P1 and P2 once.

### P5 Benchmark core and evaluation (after GO or ADJUST)
Expand to the PRD target: 50 or more accepted cases across 3 or more projects where data allows. Choose the third project by these criteria, in order: pytest-based, enough bugs in the dataset, installable with pinned old Python within the timebox, tests that run under the limits; record candidates and the choice as AGENT-DECIDED. Automate so one command handles one case. Produce per-project and pooled results with confidence intervals and paired tests: APFD (primary), Recall@K, recall at time budget, time to first failure, missed-failure rate, missed-failure rate per project, and ranking overhead versus full-suite runtime (target under 10 percent; ranking overhead excludes coverage collection; report whether it holds).

### P6 Mutation setting and ML ranker (after GO or ADJUST)
Mutation pipeline per Workflow section 3: generate mutants on the fixed revision, run the stable pre-existing tests against each, keep mutants killed by at least one test, remove duplicates on the same line, sample stratified by module so no file dominates, rank, label and score as in the case workflow, tag every row SYNTHETIC (FR9). Logistic regression ranker (FR6): scikit-learn LogisticRegression, standardised features, balanced class weights. Features come only from data available at ranking time: coverage overlap with changed lines, path and import match, test duration, stored failure history; document each feature and why it is available at ranking time in docs/features.md (AGENT-DECIDED). Train on Setting M, evaluate on real Settings A and B, split by project and by time so no case appears on both sides. The explanation lists the three largest coefficient-times-standardised-value terms. The leakage test must pass first. Report honestly if it does not beat the coverage baseline.

### P7 Real-repository CLI (FR1, FR2)
mergelens rank on a supported real repository: stored coverage and history, deterministic output, every collected test exactly once, at least one honest reason per test, advisory wording, no test marked safe. Document supported repository requirements. Run it on at least one benchmark repository at two different diffs and record the output and overhead. Stranger test: clean clone, follow only the README, record what failed and fix it.

### P8 Final report and reproducibility package
Final Markdown and JSON reports (FR10): exact commits, evaluation setting, ranking, reasons, limitations. docs/RESULTS.md with per-project and pooled results, all exclusions, deviations, limitations and negative results. One documented command per stage, pinned environments (image digests, lockfile hashes, commits), a manifest of all accepted and excluded cases. Rerun the headline numbers from a clean clone in a fresh run id and compare. README and docs consistent, no number differing between files. Annotated tag for the release. Do not push.

### P9 Agent layer (FR11, last, only after P8)
Two bounded agents on LangGraph with a replaceable model adapter: Change Analyst (read-only tools) and Test Verifier (allowlisted runner tool). They call the same library functions through an allowlist, cannot edit files, change a ranking or approve a merge, never bypass the sandbox, and treat model output as data. Default model adapter is a deterministic stub so everything runs offline at zero cost; a hosted model is a separate decision. Tests prove the allowlist and the no-edit rule. Record as AGENT-DECIDED.

## 6. Per-case procedure
1 Select from the inventory and record the source revision. 2 Build the pinned container; record image digest and lockfile hash. 3 Run the fixed revision suite three times; record stable, flaky and failing tests. 4 Collect per-test coverage and durations. 5 Apply the reverse fix patch; on failure exclude with the reason. 6 Describe the change: files, functions, lines, import links. 7 Rank with every ranker and save each ordering before reading any outcome. 8 Label by running stable tests on the reversed state; failing tests are positive labels for Settings A and B. 9 Score. 10 Write the manifest row, exclusions included, and archive logs. Step 7 finishes before step 8.

## 7. Verification
Keep scripts/verify_all.sh passing at every commit that changes code. Add sabotage checks only for new safety-critical or correctness-critical lines you introduce. After each phase run it, record the final line and commit hash in docs/PROGRESS.md. Before P4, P5, P6 and P8 run an adversarial review in a fresh session: read the code and results, try to break the work, report findings by severity, fix the high ones. Check that no feature reads outcome data and that no document number lacks a run id.

## 8. State and resumability
Maintain docs/PROGRESS.md: current phase, phase status (NOT-STARTED, IN-PROGRESS, WAITING-OWNER, DONE with date), last verifier line and commit, open blockers, next three actions, and the list of AGENT-DECIDED records awaiting owner confirmation. Update it and commit after every phase. A fresh session must be able to continue from PROGRESS.md alone.

## 9. Final deliverables and reply format
At every stop and at the end reply with: phase reached, files created, commit list, the verifier line, results with run ids (labelled TOY, REAL or SYNTHETIC), AGENT-DECIDED records, deviations, blockers, owner-actions pending, uncertainties. At the end also: the answer to the research question in one paragraph, including negative results, and the exact commands to reproduce the headline numbers.
