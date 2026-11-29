# Learned ranker features

The logistic ranker uses five values per test. Training uses killed Setting M mutants. Evaluation uses held-out real cases under the frozen project and commit-time split.

| Feature | Input available at ranking time |
| --- | --- |
| Covered changed lines | Intersection of the fixed-revision test coverage and the fixed-side coordinates of the change |
| Path match | Whether the test path matches a changed module using the existing changed-file heuristic |
| Import match | Whether static imports link the test to a changed module |
| Test duration | Duration recorded during fixed-revision coverage collection |
| Stored failures | Historical test failures available before ranking. The study supplies zero because it has no eligible pre-run failure history. |

Each fold fits its own standardizer and class-balanced logistic model on eligible synthetic rows. The three largest absolute products of coefficient and standardized feature value accompany each score. Ties use the test ID.

The evaluation freezes fold membership and verifies the fixed coverage and test history bindings before fitting. The rank command writes the held-out orders and their digests. A separate scoring command reads the real outcomes and applies the frozen cutoffs and paired comparisons. [Frozen analysis plan](analysis-plan.md)
