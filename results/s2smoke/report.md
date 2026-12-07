# Report: phase `s2smoke`

| arm | asked | failures | accuracy | p50 s | p95 s | answer-side $/q | input tokens/q | model calls/q | judge $/q |
|---|---|---|---|---|---|---|---|---|---|
| steroid | 2 | 0 | 1.00 (n=2) | 9 | 13 | $0.1226 | 48241 | 1.0 | $0.0059 |

## Per class
| class | steroid |
|---|---|
| fact | 1.00 (n=1) |
| unanswerable | 1.00 (n=1) |

Mem0 ingest this phase: 5644 adds, 22406 memories, 0 failed, $0.0000 ($0.00000/add).

## Projection for the full test (300 questions x 3 runs, both arms) [est. from this phase's means]
- Steroid: $116  |  Mem0 questions: $0  |  Mem0 ingest (5328 adds): $0
- **Projected test total: $116**  (+ dev 60q ~$8, rehearsal, contingency)
- Spend to date (all phases): $112.63; study 2: $0.26 of $250 cap

## Per question
| key | gold | steroid | mem0 |
|---|---|---|---|
| dataq:038 (fact) | main is squash-merge only, so every PR collapses to one comm | PASS | - |
| dataq:055 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | - |