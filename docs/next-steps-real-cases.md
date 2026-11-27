# Inputs for future real-case work

Before I run FastAPI or Scrapy cases, I need the following from you.

| Input | What to provide |
| --- | --- |
| Project brief | The applicable v3.0 brief sections on dataset and project selection, case inclusion and exclusion, evaluation settings, metric definitions and cut-offs, split and leakage rules, and the 21-day decision criteria. |
| Dataset | Your approved dataset and exact release, commit, or snapshot for each project. Provide the local path or approved retrieval location and the terms for accessing and retaining case artifacts. |
| Case IDs | The five approved candidate IDs per project for the pilot, their fixed and buggy revisions or the dataset mapping, and any authorized replacement IDs or replacement rule. Confirm whether these are the projects you want for the gate. |
| Network | Confirm whether local caches already contain the target repositories, dataset and build inputs. If retrieval is needed, authorize the specific sources for host retrieval or image builds. Container test runs use no network. |
| Python and the build environment | Give the intended Python minor version and dependency lock or environment instructions for each case, plus any required OS packages or build inputs. Confirm that the Ubuntu session can invoke Docker and uv and write the intended Git workspace. |
| Gate authority | Identify who will confirm the analysis plan and make the day-21 decision. Provide the brief's decision thresholds and what evidence you want in the eventual memo. |

## Proposed 21-day gate

This proposal follows the Workflow document. The schedule begins after the
inputs and authorization above are available.

| Days | Proposed work and evidence |
| --- | --- |
| 1–3 | Inventory approved cases and environments. Check Docker isolation, build the required versioned images, and record exact dataset and dependency revisions. |
| 4–8 | Attempt five approved cases per project. Record reverse-patch outcomes, elapsed time, and exclusions. The PRD lists at least ten reproducible cases across at least two projects as a gate target. Confirm the operative thresholds against the brief. |
| 9–12 | Measure stable counts, Setting A and B positive-label yield, and coverage collection cost. Prepare the analysis plan for approval on day 12. |
| 13–16 | Run the three baselines on the approved sample and conduct the scoped mutation pilot if authorized. Keep mutation results labelled synthetic. |
| 17–19 | Regenerate the metrics and curves by setting and project. Review sparse labels, baseline comparisons, exclusions, and ranking overhead. |
| 20–21 | Assemble the evidence for the decision owner to assess the brief's proceed, adjust, or stop criteria. Close the gate on day 21, including if setup remains the main activity. |
