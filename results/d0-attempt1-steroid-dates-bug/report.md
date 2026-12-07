# Report: phase `d0`

| arm | asked | failures | accuracy | p50 s | p95 s | answer-side $/q | input tokens/q | model calls/q | judge $/q |
|---|---|---|---|---|---|---|---|---|---|
| steroid | 6 | 0 | 0.67 (n=6) | 4 | 5 | $0.0199 | 6860 | 2.7 | $0.0056 |
| mem0 | 6 | 0 | 1.00 (n=6) | 4 | 4 | $0.0316 | 14378 | 1.3 | $0.0052 |

## Per class
| class | steroid | mem0 |
|---|---|---|
| decision | 0.00 (n=1) | 1.00 (n=1) |
| fact | 0.67 (n=3) | 1.00 (n=3) |
| tool-input | 1.00 (n=1) | 1.00 (n=1) |
| unanswerable | 1.00 (n=1) | 1.00 (n=1) |

Mem0 ingest this phase: 48 adds, 213 memories, 0 failed, $0.0530 ($0.00110/add).

## Projection for the full test (300 questions x 3 runs, both arms) [est. from this phase's means]
- Steroid: $23  |  Mem0 questions: $33  |  Mem0 ingest (7186 adds): $8
- **Projected test total: $64**  (+ dev 60q ~$4, rehearsal, contingency)
- Spend to date (all phases): $0.74 of $300 hard cap

## Per question
| key | gold | steroid | mem0 |
|---|---|---|---|
| d0q1 (fact) | PR 118 of entireio/git-sync: git-sync was giving up on packs | PASS | PASS |
| d0q2 (decision) | The auto fallback with error join. | FAIL | PASS |
| d0q3 (fact) | About 2 to 3 minutes. | PASS | PASS |
| d0q4 (tool-input) | soph/ssh-e2e-docker. | PASS | PASS |
| d0q5 (fact) | docs/demo-local-smart-http.sh | FAIL | PASS |
| d0q6 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | PASS |