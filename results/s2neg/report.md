# Report: phase `s2neg`

| arm | asked | failures | accuracy | p50 s | p95 s | answer-side $/q | input tokens/q | model calls/q | judge $/q |
|---|---|---|---|---|---|---|---|---|---|
| steroid | 63 | 0 | 0.63 (n=21) | 7 | 22 | $0.0723 | 26326 | 1.0 | $0.0059 |

## Per class
| class | steroid |
|---|---|
| unanswerable | 0.63 (n=21) |

Mem0 ingest this phase: 5644 adds, 22406 memories, 0 failed, $0.0000 ($0.00000/add).

## Projection for the full test (300 questions x 3 runs, both arms) [est. from this phase's means]
- Steroid: $70  |  Mem0 questions: $0  |  Mem0 ingest (5328 adds): $0
- **Projected test total: $70**  (+ dev 60q ~$5, rehearsal, contingency)
- Spend to date (all phases): $122.35; study 2: $9.98 of $250 cap

## Per question
| key | gold | steroid | mem0 |
|---|---|---|---|
| cipher-box:054 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | - |
| cipher-box:062 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | - |
| cli-computermo:059 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL,PASS,PASS | - |
| cli-computermo:061 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | - |
| cli-peyton:054 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL,FAIL,FAIL | - |
| cli-peyton:063 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | - |
| cli-pfleidi:056 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | - |
| cli-pfleidi:063 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL,PASS,FAIL | - |
| code-insights:055 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | - |
| code-insights:056 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL,PASS,FAIL | - |
| dataq:055 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | - |
| lock-code-manager:058 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL,FAIL,PASS | - |
| lock-code-manager:060 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL,FAIL,PASS | - |
| reh-agentmux:003 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,FAIL,FAIL | - |
| reh-agentmux:004 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL,FAIL,FAIL | - |
| reh-git-sync:028 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | - |
| reh-git-sync:030 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL,PASS,PASS | - |
| reh-git-sync:031 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,FAIL | - |
| right-agent:057 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL,PASS,FAIL | - |
| right-agent:059 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL,FAIL,PASS | - |
| right-agent:061 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | - |