# Results: Steroid 0.4.4 vs Mem0 OSS on real coding-agent sessions

**Pre-registered decision: WIN on accuracy, fails the unanswerable floor.** Steroid 0.4.4 answered more questions correctly than Mem0 (78.7% vs 55.2%,
+23.4 points, 95% CI +17.6 to +29.4), but said "not found" correctly on only 57.5% of questions with no answer, below our pre-set 90% bar.
Results are for Steroid 0.4.4 with gpt-4o as the agent model.

## Headline numbers
- The same 300 test questions as study 1, about 8 real developers' past coding sessions (SWE-chat, 240 sessions), each asked 3 times.
- Same answer model (gpt-4o) and same judging for every system. Mem0 (open source, `mem0ai` 2.2.1, its own benchmark harness) and Steroid 0.4.2 answers are
  from study 1 and were judged again in the same batch as 0.4.4's.
- **Steroid 0.4.4 78.7%, Mem0 55.2%, Steroid 0.4.2 35.7%.** 0.4.4 − Mem0: +23.4 points [+17.6, +29.4]. 0.4.4 − 0.4.2: +43.0 points [+36.9, +49.1] (improved).
  The rule fixed in advance (PREREGISTRATION-2.md) calls the comparison with Mem0 "WIN on accuracy, fails the unanswerable floor".

| | Steroid 0.4.4 | Mem0 | Steroid 0.4.2 |
|---|---|---|---|
| Decisions ("why did we...", n=66) | 85.9% | 66.7% | 30.8% |
| Facts (n=70) | 81.0% | 53.8% | 23.8% |
| Dates ("when did we...", n=41) | 79.7% | 65.0% | 39.8% |
| Files ("which file did we change...", n=83) | 80.7% | 28.9% | 18.9% |
| Not discussed (should say so, n=40) | 57.5% | 83.3% | **95.0%** |
| Picked the session holding the answer (answerable runs) | 98.5% | - | 36.7% |
| Said "nothing found" on an answerable question | 0.1% | 18.2% | 52.7% |
| Latency, median / 95th percentile | 6 s / 23 s | 5 s / 12 s | 7 s / 24 s |
| Answer-side cost per question (gpt-4o list price) | $0.065 | $0.025 | $0.054 |
| Index build | no LLM | gpt-4o-mini extraction of every message: 5,328 calls, $6.41 | no LLM |

0.4.4 led Mem0 in all 8 developer histories (74-84% vs 45-64%).

## Why 0.4.4 gained, and where it is weak
- 0.4.4 replaces the LLM session picker with keyword search, on-device embeddings and a reranker over full turn text (no LLM call). It picked the session
  that held the answer in 98.5% of answerable runs (0.4.2: 36.7%), answered 99.9% of them, and was right 82% of the time when it answered (Mem0 62%).
- It now always hands the answer model ten past turns. On questions about things never discussed, gpt-4o then often summarised "the most relevant past
  context" instead of saying nothing was found: 69 of 120 runs were correct (10 questions right in all 3 runs, 5 in none). 0.4.2's strength here came
  from its picker choosing nothing. 0.4.4 has no score cut-off for "nothing relevant found"; that is the fix to make next.

## How this was run (so it can be checked)
- Pre-registered before any study-2 OpenAI call: `PREREGISTRATION-2.md` (commit `1ed4fb7`), frozen after a dry run on non-test questions at `FREEZE-2.md`
  (commit `7110a3c`). The owner chose to run the registered build after seeing the dry run (no change to anything).
- Steroid 0.4.4 = the public release asset (sha256 `b9a4c98d…`) and its model pack (`ae8002a2…`), reranker forced on, one machine (Apple M4 Max).
- Session files checked byte for byte against study 1's; 0.4.4 indexed the same 240 sessions and 5,962 turns (9 sessions dated 1-3 days earlier, all
  inside the session, which is what the date rule scores).
- Harness changes after the pre-registration: `DEVIATIONS-2.md` (S2-D1 to S2-D3). None changed a system, a question or the scoring.
- Judge audit: a blind 20% sample of the judged 0.4.4 answers (155) was re-graded by a GPT, Gemini and Kimi panel: 94.2% agreement (study 1: 94.5%);
  panel pass rate 80.0% vs judge 76.8%. Re-judging study 1's answers in this batch gave Mem0 55.2% (study 1: 56.1%) and 0.4.2 35.7% (35.3%).
- 900 runs, 0 failures, 0 selection fallbacks; selection 1.8 s median; peak memory per MCP server up to 1.2 GB.
- OpenAI spend for this study: USD 83.30 (cap 250); both studies together USD 195.67.

## Limitations
The 300 questions are reused from study 1 (seen by the evaluator for aggregate diagnosis only; Steroid's team never saw them), and 0.4.4's selection step
was tuned on non-test questions from the same eight projects. Mem0's and 0.4.2's answers date from study 1 (same versions). Coding-agent sessions only, 8
developers, 30 sessions each, mostly Claude Code. gpt-4o as the agent model only. Questions and verification were done with AI, not by people. Mem0 did
not review the setup; Mem0's hosted platform was not tested.
