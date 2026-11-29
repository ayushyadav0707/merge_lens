# PyBugHive gate inventory

Pinned source is the CC BY 4.0 PyBugHive offline dump v1.0.0 part 1,
DOI `10.5281/zenodo.8339477`. Numeric issue IDs were read from the
archive metadata using version-specific HTTPS ranges and checked against
ZIP sizes and member CRCs. Both full downloads passed the publisher's
checksums, and the local metadata matched the range-read fingerprints.
The inventory records SHA-256 for the
metadata, the original member name, exact fix and listed parent commits.
The archived candidates total 38 Black and 11 Poetry issues.
[Deposit and publisher checksums](https://zenodo.org/records/8339477) · [Queue receipt](../reports/gate-2026-11-29/queue.json) · [Archive and source receipts](../reports/gate-2026-11-29/sources.json)

| Project | Primary candidates in issue order | Reserves in issue order |
| --- | --- | --- |
| Black | 46, 55, 59, 60, 74 | 80, 95, 111, 112, 130 |
| Poetry | 2657, 3077, 3079, 3098, 3112 | 3115, 3213, 3224, 3263, 3303 |

Verify the upstream source pins, archived checkout identity, and
applicable upstream notices before using a case. Use the published
environment metadata to inform locks, and run the tests in MergeLens's
offline sandbox. Black #1493, from later in the Black issue sequence,
is the prior pilot and contributes zero cases to these queues.
[Gate preparation](gate-preparation.md) · [Working brief](substitute-brief.md)
