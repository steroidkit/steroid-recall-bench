# Pre-registered analysis: phase `test` (300 questions x 3 runs per arm)

**Decision (pre-registered rule): LOSS**

- Steroid accuracy: 35.3%   |   Mem0 accuracy: 56.1%
- Paired difference (Steroid - Mem0): -20.8 points, 95% CI [-26.9, -14.8], n=300 questions (174 with different per-question scores)

| | Steroid | Mem0 |
|---|---|---|
| decision (n=66) | 29.8% | 68.7% |
| fact (n=70) | 22.9% | 53.3% |
| temporal (n=41) | 39.8% | 65.0% |
| tool-input (n=83) | 18.9% | 30.9% |
| unanswerable (n=40) | 95.8% | 83.3% |
| answerable questions where it said nothing was found | 52.7% | 18.2% |
| failed runs (timeouts etc., scored wrong) | 0 | 0 |
| latency p50 / p95 (s) | 7 / 24 | 5 / 12 |
| answer-side cost per question | $0.0537 | $0.0251 |
| answer-side input tokens per question | 9019 | 13096 |

| unit | Steroid | Mem0 |
|---|---|---|
| cipher-box (n=42) | 37.3% | 61.1% |
| cli-computermo (n=37) | 38.7% | 55.9% |
| cli-peyton (n=36) | 27.8% | 64.8% |
| cli-pfleidi (n=40) | 36.7% | 54.2% |
| code-insights (n=32) | 35.4% | 55.2% |
| dataq (n=38) | 22.8% | 47.4% |
| lock-code-manager (n=37) | 41.4% | 47.7% |
| right-agent (n=38) | 42.1% | 62.3% |
