MergeLens Workflow




  MergeLens Workflow
  Version 1.0. 27 November 2026. How the project runs, from the first day to the final report.


  1. Project workflow
  The 21-day gate comes first, and its memo decides whether the rest gets built. Each later
  phase ends with an exit check, and every decision goes into a dated log.

     Day 1-3    Setup and dataset inventory
        |
     Day 4-8    Reproduce 5 cases each for Scrapy and FastAPI
        |
     Day 9-12   Extract labels, measure Setting A yield
        |
     Day 12     FREEZE the analysis plan
        |
     Day 13-16 Baselines and mutation pilot
        |
     Day 17-19 Metrics and first curves
        |
     Day 20-21 Gate memo
        |
        +--------------------+---------------------+
        |                    |                     |
       GO                 ADJUST              STOP or SWITCH
        |                    |                     |
      Build phases      Narrow the question    Choose another project
      M1 to M5          then build             No agents


  Hard stop at day 21. If setup is still the main activity, take the stop branch.


  2. Per-case benchmark workflow
  Every case, every project, same steps. Each step writes a file that the next step reads.

     1. Select. Take a case from the dataset and record the source revision.
     2. Build. Create the pinned container and lock the dependencies.
     3. Baseline run. Run the fixed revision's suite three times and record stable, flaky and
        failing tests.




                                                                                           Page 1 of 5
MergeLens Workflow




     4. Collect. Gather per-test coverage and durations on the fixed revision.
     5. Reverse. Apply the reverse fix patch. If it fails, exclude the case with the reason.
     6. Describe. Parse the reversed change into files, functions and lines.
     7. Rank. Run every ranker and save each ordering before reading any outcome.
     8. Label. Run the stable tests on the reversed state. Failing tests are positive labels for
        Settings A and B.
     9. Score. Compute metrics for each ranker and setting.
   10. Record. Write the manifest row, including exclusions, and archive logs.

  Step 7 must finish before step 8. The leakage test enforces this order.


  3. Mutation workflow, Setting M
     1. Generate mutants on the fixed revision.
     2. Run the stable pre-existing tests against each mutant.
     3. Keep mutants killed by at least one test. Remove duplicates on the same line.
     4. Sample across modules so no file dominates.
     5. Rank, label and score exactly as in the per-case workflow.
     6. Tag every row as synthetic.




                                                                                               Page 2 of 5
MergeLens Workflow




  4. Experiment workflow

    Stage            Rule

    Plan             Write the hypotheses, primary metric, cut-offs and
                     exclusion rules, then freeze on day 12

    Run              Each run gets a run id, the plan hash, seeds and the
                     MergeLens commit

    Change           Any change after the freeze goes in the deviation
                     log with date and reason

    Evaluate         Report all settings, all projects and all exclusions,
                     including negative results

    Repeat           A rerun creates a new run id. Old results are never
                     overwritten




  5. User workflow, rank command
     1. Install the tool and point it at a Python repository that uses pytest.
     2. Run the rank command with a base and a head revision.
     3. Read the ordered list. Each test shows its reasons.
     4. Run the top tests first. Keep running the full suite in continuous integration.
     5. Treat the ranking as advice. Unselected tests are not marked safe.


  6. Development workflow

    Area                            Practice

    Branches                        Short-lived branches from main, one task each

    Commits                         Small, with a message that says why

    Tests                           Write tests for the evaluation code before the code
                                    itself

    Continuous integration          Unit, property, leakage and toy integration tests on
                                    every push. Heavy runs stay local



                                                                                           Page 3 of 5
MergeLens Workflow




    Area                     Practice

    Review                   Read your own diff before merging. Check that no
                             feature reads outcome data

    Tasks                    One issue per task with an acceptance line copied
                             from the PRD

    Docs                     Update the README and the manifest notes in the
                             same change as the code


  Definition of done for a task. The code works, tests pass, results are reproducible from a
  clean clone, and the README reflects it.


  7. Weekly cadence

    Day                    Activity

    Monday                 Pick the week's tasks from the roadmap. Check the
                           exit condition for the current phase

    Tuesday to Thursday    Build and run experiments

    Friday                 Count accepted and excluded cases, update the
                           deviation log, write three lines on what you learned




  8. Decision log
  Keep one dated entry per decision. Copy this form.

     Date:
     Decision:
     Evidence:
     Alternatives considered:
     What would change this decision:




  9. Handoffs to other documents
        Requirements and acceptance criteria are in the PRD.




                                                                                        Page 4 of 5
MergeLens Workflow




        Data structures, algorithms and test strategy are in the Technical Design Document.
        Components and trust boundaries are in the Architecture document.
        Dataset choices, the gate rules and the research design are in the MergeLens v3.0
        project brief.




                                                                                        Page 5 of 5
