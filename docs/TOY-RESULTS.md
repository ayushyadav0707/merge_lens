# TOY DATA case inventory

Seed 773 generated 12 local toy cases from the prototype working copy at MergeLens HEAD 4f90072113536bc0104d542afaba631ba4ba4848. The working copy included uncommitted implementation changes.

All 12 reverse patches applied in disposable checkouts. The failing-test position is the designed position in lexicographic order among the pre-existing tests. It comes from the generator.

| Case | Changed function | Designed failure position | Buggy commit | Fixed commit | Reverse patch |
| --- | --- | ---: | --- | --- | --- |
| toy-01 | toy3.op2 | 12 | 83465412b88f00c1b3e62cd8cc72cd5c6bacf93b | 78946a7ba6a8bf77f4fe9492ec7fbe4aa55dfd09 | Applied |
| toy-02 | toy2.op0 | 7 | b185d76a98e3b312740bef80611da77fb0af4c1e | 538835a88257895b2985a6be5dafdfc1fba15498 | Applied |
| toy-03 | toy1.op1 | 5 | b9045e9d8f00001ed682ce978d2b83e426a028e2 | a62ee8e5b3c39affe60f0a9656216a98cea3546e | Applied |
| toy-04 | toy0.op0 | 1 | b84a0eb8ab295abdfd32ff06f5b5e5ad0abb53d7 | 1b0667b3f31ea7625dc54523bbcb37e72783a2b8 | Applied |
| toy-05 | toy0.op1 | 2 | f6867c0b0ba7004e9472755ce272792c6288a6c6 | f043302b19f80f028f5ab6fc22b4f7d0792c1b39 | Applied |
| toy-06 | toy1.op0 | 4 | bd87812ca822b6ad24f1d39be820bb2470c5cb31 | 5f223f497ce528e5fe5eab2bfd6c2f0f36328bf7 | Applied |
| toy-07 | toy2.op2 | 9 | 7204fa1c1a58f425fc12aac9003f8bc1b44ef0ba | 22916fe400d3a080a994f80766e8e34190059e35 | Applied |
| toy-08 | toy3.op1 | 11 | ae81d9b6ae576287f0dc5037c45550053bddcad0 | 68184ea45a000ce5e7f1b193b22ed8a1db3428af | Applied |
| toy-09 | toy3.op0 | 10 | 88bd652f6bc25b823b44517ddb10f2f76a4d50a3 | 22364afb1fd380f73e47c078595a3e73b9680818 | Applied |
| toy-10 | toy1.op2 | 6 | 9322aaf0ab8ac59c45c8d0fadc3e822f00a1785b | b7684b242e6a5fadb695a8f279f05b7cc1de4c7c | Applied |
| toy-11 | toy2.op1 | 8 | d3e84ddefbf0bfd538ec4a9ee66eb2ddbb85e111 | a33769dea8715ddbbe8427be4ecca2781d4ad84b | Applied |
| toy-12 | toy0.op2 | 3 | bafc490abd9f743d01eb1ff8b3ea410c6106c82a | e3e9d05df2d240a5021deafba13b17c822bc26ae | Applied |

## Evaluation status

Docker execution is blocked. Coverage, measured labels, rankings and metrics for these 12 cases are pending.

| Setting | Eligible tests | Rankers | Measurements |
| --- | --- | --- | --- |
| A | Stable, unchanged pre-existing tests | Random, changed-file, coverage-based | Pending |
| B | All stable fixed tests | Random, changed-file, coverage-based | Pending |

The benchmark command in STATUS.md writes the measured results table and report after a successful run.
