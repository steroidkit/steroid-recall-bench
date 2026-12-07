# Results: Steroid 0.4.2 vs Mem0 OSS on real coding-agent sessions

**Pre-registered decision: LOSS.** Mem0 scored higher on this benchmark (56.1% vs 35.3%). Here is why, and what we are changing.

## Headline numbers
- 300 test questions about 8 real developers' past coding sessions (SWE-chat, 240 sessions), each asked 3 times to each system.
- Same answer model (gpt-4o) and same judging for both. Mem0 run with its own benchmark harness and prompts (open source, `mem0ai` 2.2.1).
- **Steroid 35.3%, Mem0 56.1%.** Paired difference -20.8 points, 95% CI [-26.9, -14.8]. The rule fixed in advance (PREREGISTRATION.md) calls this a LOSS.

| | Steroid | Mem0 |
|---|---|---|
| Decisions ("why did we...", n=66) | 29.8% | 68.7% |
| Facts (n=70) | 22.9% | 53.3% |
| Dates ("when did we...", n=41) | 39.8% | 65.0% |
| Files ("which file did we change...", n=83) | 18.9% | 30.9% |
| Not discussed (should say so, n=40) | **95.8%** | 83.3% |
| Said "nothing found" on an answerable question | 52.7% | 18.2% |
| Latency, median / 95th percentile | 7 s / 24 s | 5 s / 12 s |
| Answer-side cost per question (gpt-4o list price) | $0.054 | $0.025 |
| Index build | no LLM, seconds | gpt-4o-mini extraction of every message: 5,328 calls, $6.41 |

Mem0 was faster per query and cheaper per question; its cost sits at ingest time.

## Why Steroid lost
- Steroid first chooses which past sessions to read (Step 1), using session titles and the start of each prompt. It chose the session that held the answer in only **37%** of the answerable runs.
- So it answered only 47% of the answerable runs (Mem0: 82%). When it did answer, it was right 55% of the time (Mem0: 63%).
- Most of the gap is finding the right session, not answering once it is found.
- Where Steroid did better: it almost never invented an answer to a question that was never discussed (95.8% vs 83.3%).

## What we are changing
A new selection layer (keyword plus semantic search over full turn text, with a reranker) replaces title-only selection. It was evaluated in a separate, pre-registered study (study 2, Steroid 0.4.4: `results/0.4.4/`). Note: the owner later chose to reuse these 300 test questions for study 2 instead of a fresh set, so the before/after is paired on identical questions; this is disclosed there.

## How this was run (so it can be checked)
- Pre-registered before any dev or test run: `PREREGISTRATION.md` (commit `03baac9`), frozen at `FREEZE.md`.
- Harness fixes after the pre-registration are listed in `DEVIATIONS.md` (D1-D5). None changed either system, the questions or the scoring.
- Questions: written with AI assistance from the sessions, then verified blind by a five-model jury (Claude Opus and Sonnet, GPT-6.1 Sol, Gemini 4 Argon, Kimi K3). The test questions are published with this result (`questions/final_test.jsonl`) and match the hashes committed at `03baac9` (file and all 300 per-question hashes checked on 2026-12-08).
- Judge audit: a blind 20% sample (311 answers) was re-graded by a GPT, Gemini and Kimi panel. It agreed with the judge on 94.5%, with the same pass rates per system (Steroid 32.2% vs 32.9%, Mem0 55.4% vs 54.1%).
- All answers, verdicts, configs and patches are in this repository. Total OpenAI spend for the whole study, including question preparation, rehearsals, dev and test: USD 112.37.

## Limitations
Coding-agent sessions only, 8 developers, 30 sessions each. Steroid's selection step ran on gpt-4o here (production uses a cheaper model). Mem0's session dates came from a header and its `custom_instructions` option, because Mem0 OSS does not accept timestamps. Three of the eight histories come from the project of the tool that captured the dataset. Questions and verification were done with AI, not by people. Mem0 did not review the setup.
