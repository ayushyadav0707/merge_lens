# TOY DATA benchmark results

MergeLens generated these fixtures. The changes target functions that the
tests exercise directly, so coverage-based APFD close to one is expected
here. These measurements demonstrate the toy workflow. Ranking quality
on real repositories remains unmeasured.

Run `6fc97be3d24f4803a2a133e6688258c3` completed in WSL on 27 November 2026 in about 100 seconds. The workspace was clean at MergeLens commit `7d0917981760f9f379cee2258eaa67015d29a6d1`. The sandbox used image `sha256:a40a822fe84d2938303c7c7c54b51a56952e281e4b09cee492ce0a70b74dac36`. The case generator, random baseline, and bootstrap used seeds 773, 417, and 953 respectively.

All 12 generated cases were accepted, and all reverse patches applied. Each case had one positive in Setting A. Six cases had one positive in Setting B and six had two. The inventory's designed failure position is the lexicographic position among the pre-existing tests.

## TOY DATA case inventory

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

## TOY DATA evaluation

Setting A uses stable, unchanged pre-existing tests. Setting B uses all stable tests on the fixed revision. Each metric is a mean across 12 cases. APFD intervals use 10,000 bootstrap resamples. The random baseline averages 1,000 saved permutations per case and setting.

| Setting | Ranker | APFD (95% CI) | Recall@3 (PROVISIONAL) | Recall at 10 ms (PROVISIONAL) | Time to first failure (ms, PROVISIONAL) | Missed-failure rate at 3 (PROVISIONAL) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| A | Random | 0.50238 [0.49738, 0.50736] | 0.25258 | 0.93025 | 5.24 | 0.74742 |
| A | Changed-file | 0.87500 [0.84028, 0.91667] | 1.00000 | 1.00000 | 1.66 | 0.00000 |
| A | Coverage-based | 0.95833 [0.95833, 0.95833] | 1.00000 | 1.00000 | 0.69 | 0.00000 |
| B | Random | 0.58972 [0.54086, 0.63798] | 0.23796 | 0.81925 | 5.23 | 0.76204 |
| B | Changed-file | 0.91132 [0.87553, 0.94658] | 0.91667 | 1.00000 | 2.63 | 0.08333 |
| B | Coverage-based | 0.95994 [0.95913, 0.96074] | 1.00000 | 1.00000 | 1.94 | 0.00000 |

The four metrics after APFD use the provisional definitions in the prototype status. [Metric definitions](STATUS.md#step-7-evaluation)

Coverage-based ranking put a failing test first in every case under both settings. The paired APFD comparison with changed-file gave a two-sided Wilcoxon p-value of 0.0078125 in Setting A and 0.0625 in Setting B, with eight and five nonzero differences respectively. These results describe the generated toy cases and their measured timings.

All 72 score rows, 30 bootstrap intervals, and six paired comparisons were recomputed from the saved rankings, labels, and test durations. The raw report and CSV are in this checkout's ignored run directory under `tests/fixtures/.pytest_cache/toy-runs/6fc97be3d24f4803a2a133e6688258c3`. Running `bash scripts/run_toy_benchmark.sh` produces a new run directory.
