# Pre-registration: Steroid 0.4.2 vs Mem0 OSS on real coding-agent sessions
Status: **REGISTERED 2026-12-03**, signed off by the owner (aashish2604) and pushed publicly BEFORE any dev or test run.
Changes after this commit are allowed only as listed in section 8 and are logged in `DEVIATIONS.md`.

## 1. Question
On questions about real developers' past coding sessions, how often does each system answer correctly when asked to recall from that
history: **Steroid** (public release v0.4.2) vs **Mem0 open source** (its own benchmark harness, current SDK)?
Primary metric: answer accuracy (binary). One primary comparison, so no multiple-comparison correction is needed.
This study covers the current public build only. A cost-saving successor is a separate, later study.

## 2. Systems (pinned)
| | Steroid | Mem0 OSS |
|---|---|---|
| Version | v0.4.2, `steroid-macos-arm64` sha256 `66c0577b26d9910376a1a0490dc6e96e0521707033a71102ff6596e07826a08f` (public release asset) | `mem0ai==2.2.1`, harness `mem0ai/memory-benchmarks@4b61c5d` + 2 published compatibility patches (`phase0/patches/`), Qdrant `sha256:688a2aad51c5d5321b475f797ba54d706c712988b80a20d4a56bc70b321f3649` |
| Ingest | its own readers index the native transcripts; no LLM | `gpt-4o-mini` extraction + `text-embedding-3-small`; one user per unit; sessions in date order |
| Retrieval | its 3-step recall over MCP, caller = OpenCode on `openai/gpt-4o` | search top_k=200 with Mem0's own client |
| Answer | gpt-4o (through OpenCode) | gpt-4o with Mem0's own answer prompt |
| Judge | see section 6 (identical for both arms) | same |

Disclosed differences and choices:
- (a) In this run Steroid's Step 1 (session selection) also uses gpt-4o, because OpenCode exposes one model; production uses a cheaper model.
- (b) Mem0 ingests each message pair with a `(Session "<title>" · <agent> · <date>)` header and Mem0's own `custom_instructions` parameter, so each memory keeps the
  session date and title. Mem0 OSS rejects `timestamp` (platform-only) and otherwise stamps memories with the ingest date.
- (c) Both systems get the SAME single date per session: its last activity, in UTC (Steroid derives it from the file time; Mem0 gets it in the header).
  Steroid sandboxes run with `TZ=UTC` because the dataset's timestamps are UTC.
- (d) Synthetic agent-injected "user" turns (task notifications, teammate messages, context-compaction summaries, bash input/output, skill preambles) are
  excluded from Mem0's ingest; Steroid reads the raw files unchanged, as it would on a real machine.
- (e) Mem0 OSS only, not the hosted platform. The setup was NOT reviewed by Mem0 before the run (owner decision). Every config, patch and output is public.

## 3. Data
SWE-chat (SALT-NLP, ODC-BY), pinned revision `202b071f18e03c79df5a7287565ce2ebc5ee7756`. Eight units, each ONE contributor's history of ONE project
(permissive licence, non-fork): entireio/cli x peyton-a, x pfleidi, x computermo; onsails/right-agent; FSM1/cipher-box; melagiri/code-insights;
raman325/lock_code_manager; TheurgicDuke771/DataQ. Eligible session = raw transcript, >= 3 prompts, normal kind, known user. Up to 30 sessions per unit,
chosen by seeded hash (`seed` in `configs/bench.yaml`), stratified by agent: 240 sessions. Manifest hash `612a0beac3d162e544cdebb81375a9edb93a59fa1414983c0e1c37cc721523c8`.
Agents: Claude Code (all units, 209 sessions), Codex (4 units, 26), Cursor CLI (1 unit, 5). OpenCode sessions excluded (dataset format not readable without conversion).
Index check before any run: Steroid indexed 240/240 test sessions, and its session date matched the transcript's last-activity UTC date for 240/240.
Three of the eight units come from `entireio/cli`, the project of the tool that captured the dataset (different contributors).

## 4. Questions
Evidence windows (one prompt/response pair) were picked by script (seeded). Questions were drafted from the windows by Claude under written rules
(`questions/DRAFTING-INSTRUCTIONS.md`), validated by script (verbatim evidence, duplicates, banned phrases) and filtered by a closed-book check
(gpt-4o with no memory; 2 of 375 dropped as guessable).
The owner could not review them (other people's repositories), so every question was VERIFIED BY A CROSS-FAMILY AI JURY, blind to the gold answer
(no OpenAI API credit was used for verification). Jury: Claude Opus, Claude Sonnet, GPT-6.1 Sol, Gemini 4 Argon, Kimi K3 (the last three through GitHub Copilot).
- Stage A (all 348 answerable questions): voters answered from the evidence passage; a strict majority had to match the gold. Result 348/348.
- Stage B (all 57 unanswerable questions plus a seeded sample of 24 answerable ones): voters searched the project's full raw history blind; every voter had to agree.
  Result 79/81: one "unanswerable" question turned out to be answered in the history, and one answerable question was ambiguous.
- Grading of voter answers: dates, file names, "not found" and unanswerable answers by deterministic rules; free-text answers by a GPT-6.1 Sol judge with a Claude
  Sonnet second opinion on every judge FAIL and a Gemini tie-break on disagreement. Every AI judge first passed a blind canary set (caught 18/18 planted wrong answers).
- Date questions: gold is the evidence turn's own UTC date. Two date questions on Cursor sessions (which store no per-message times) were dropped as weak ground truth.
- Rejected questions were replaced from a spare pool (same unit and class where possible).
Classes: tool-input (which file), decision (why/what we decided), fact, temporal (when), unanswerable (topic from another project). Final sets: dev 60, test 300.
About half of the answerable questions have answers that appear only in assistant or tool text, not in titles or user prompts.
Hashes: `questions/FINAL_HASHES.json` (dev file sha256 `7e99f1d339395bbd074382c9cb12c8500c34bd023f501325d06ecfac898d3d42`, test file sha256
`6d3b5323ad26f4f32d4ed29992792af7623d412548317ebe070546314a93e901`, plus one sha256 per test question over `question || gold`). The test questions stay private
until the results are published, then they are released and must match these hashes.
Not covered: commit-linked "what changed", knowledge-update and explicit cross-agent handoff questions. Evidence is mostly Claude Code (240 of 260 answerable test
questions; Codex 17, Cursor 3), so no claim is made about cross-agent recall. Limitations of the verification: AI, not human; questions drafted by Claude; a Grok juror
was stopped early to save budget and excluded; an earlier GPT-4o (API) round is kept on disk for the record but not used.

## 5. Procedure
Dev: 60 questions x 1 run per arm. Purpose: show the full pipeline works on the real units. No tuning of either system on dev or test.
After dev, the artifacts are frozen (gate G1) and the test runs: 300 questions x 3 runs per arm, in batches of 100 with a spend check between batches.
The test split is run ONCE per arm on the frozen artifacts. Infrastructure failures (provider errors, rate limits) are retried and logged; a timeout (600 s) or an
unanswered run counts as incorrect. No result is rerun because of its content. Hard spend cap USD 300 for the whole study (OpenAI API, eval runs only).

## 6. Scoring and decision rule
Scoring, identical for both arms:
- Date questions: by rule. Correct iff the answer names at least one date and every date it names lies within the evidence session's UTC span
  (both systems see one date per session, so a date inside the session counts as correct).
- All other questions: gpt-4o judge with Mem0's own judge prompt plus an explicit note: for answerable questions, declining or "not found" is incorrect and only the
  core fact asked for must match; for unanswerable questions, saying the information is not available is correct and any specific answer is incorrect.
Per question: mean of PASS=1/FAIL=0 over the 3 runs, per arm. Difference = Steroid minus Mem0, paired by question; 95% CI by percentile bootstrap resampling
questions (10,000 resamples, seed 20261202).
- **WIN**: CI entirely above 0 AND point difference >= 5 points.
- **LOSS**: CI entirely below 0.
- **TIE**: otherwise.
Secondary (descriptive, no claims): per class, per unit, answer-side tokens, cost, latency percentiles, Mem0 ingest cost, Steroid's abstention rate on answerable questions.
Judge audit (replaces the planned human audit, which the owner cannot do on other people's repositories): a blind 20% sample of test answers (arm labels hidden) is
re-graded by a cross-family AI panel (GPT, Gemini, Kimi via Copilot, majority). Judge-panel agreement is reported; if it is poor, the panel result is reported next to the
judge result. Disclosed as AI, not human.

## 7. Sentences decided in advance
WIN: "On 300 questions about real developer coding sessions (SWE-chat), Steroid answered N% correctly vs M% for Mem0 (open source, its own benchmark harness
and the current SDK), with the same answer model and judge (gpt-4o). Difference D points (95% CI a-b). Every config and output is public."
TIE: "On real coding sessions, Steroid matched Mem0's accuracy (N% vs M%, within the margin of error), with no LLM calls to build its index."
LOSS: "Mem0 scored higher on this benchmark (M% vs N%). Here is why, and what we are changing." Accuracy is then not the headline; the fallback is coverage and provenance.
Never say: "#1", "SOTA", "most accurate", "X times better", anything about Mem0's hosted platform, "independent", or "Mem0 can't ..." unless verified on the version run.
Always say that Mem0 is faster per query if measured, that results are for coding-agent sessions only, and that the questions were written by us with AI assistance and
verified by AI.

## 8. Allowed changes, deviations, errata
Before the test run (gate G1): crash or integration fixes in the harness only, each logged in `DEVIATIONS.md` with a new public commit. No change to either system,
the questions or the scoring because of dev accuracy numbers. After the freeze: no changes at all. Errors found after publication are corrected in public with a dated erratum.

## 9. Known limitations
Small haystack per unit (30 sessions) compared with a long-time user; Step 1 on gpt-4o instead of production's cheaper model; Mem0 date handling via a header and
custom instructions; three of eight units from the capture tool's own project; one run on dev; the eval judge is an LLM (audited by an AI panel, not perfect);
questions written and verified with AI; evidence mostly from Claude Code sessions.

## 10. Commitments (owner sign-off: agreed 2026-12-03)
1. The result is published whatever it is, including a loss.
2. If Steroid loses, accuracy is not the headline; the fallback is cross-agent coverage and provenance, with no accuracy wording.
3. The test split is run once on the frozen binary. No tuning on the test split.
