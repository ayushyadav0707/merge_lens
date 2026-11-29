# MergeLens owner actions

## 1. Clarify the BugsInPy terms

The P1 candidate is FastAPI bug 4 from BugsInPy commit
`11c5f1eea954a42132cfd06bf257766a7963e0fd`. The pinned repository and public
licence discussion leave the terms for the planned use unverified.
Contact lead author Ratnadira Widyasari at `ratnadiraw@uvic.ca` or use the
open upstream thread. No contact has been sent.
[Author contact](https://ratnadiraw.github.io/) · [Upstream issue #94](https://github.com/soarsmu/BugsInPy/issues/94)

Suggested message for review

> Could you clarify the terms for using BugsInPy commit
> 11c5f1eea954a42132cfd06bf257766a7963e0fd for private reproducibility
> research and publishing aggregate evaluation results? We plan to keep
> dataset contents local and publish manifests, hashes, and retrieval
> instructions. Please identify any separate terms for the metadata,
> bundled patches, and bundled tests.

Share the written terms or a stable link to the applicable grant. If the
chosen pilot cannot proceed on those terms, confirm a revised pilot and
dataset. PyBugHive is a possible fallback for supported projects. Its
published case list does not contain the required FastAPI pilot, and the
CC BY 4.0 terms observed in P0 apply to the named version 1 part 1 deposit.
[Official case list](https://pybughive.github.io/details.html) · [Deposit terms](https://zenodo.org/records/8339477)

## 2. Confirm or overrule P0 decisions

Review the working brief, pinned case queues, dataset restrictions, and
approved interpreter source. Reply with any override to record before
the relevant work proceeds. The working brief and inventory carry an
agent approval under MASTER-FULL.md.
[P0 decisions](decision-log.md#agent-decided-benchmark-dataset-terms)

The interpreter base was built in WSL. There is no outstanding manual
base-image download. Rebuild commands and lock hashes are recorded with
the environment receipt. [P0 environments](environments.md)
