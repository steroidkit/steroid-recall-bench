# Pre-registration 2: Steroid 0.4.4 vs Mem0 OSS (and vs Steroid 0.4.2) on real coding-agent sessions
Status: **REGISTERED 2026-12-07**, committed and pushed by the owner's account (aashish2604) BEFORE any study-2 OpenAI call (dry run included).
Owner GO 2026-12-07: run on the released 0.4.4, hard cap USD 250, with the evaluator's proposed defaults (as written below).
Changes after this commit are allowed only as listed in section 8 and are logged in `DEVIATIONS-2.md`. Study 1's files (`PREREGISTRATION.md`, `FREEZE.md`,
`DEVIATIONS.md`, `results/test/`) are not changed.

## 1. Questions
- **H1 (headline):** on the 300 study-1 test questions, how often does Steroid **0.4.4** answer correctly vs **Mem0 OSS** (study-1 answers)?
- **H2 (before/after):** on the same questions, Steroid 0.4.4 vs Steroid 0.4.2 (study-1 answers).
- Secondary (descriptive): five supplements (section 4b), each Steroid 0.4.4 vs Mem0.
One headline comparison (H1). H2 and the supplements are reported with their own intervals and are labelled as secondary; no multiple-comparison claim is made.

## 2. Systems (pinned)
| | Steroid 0.4.4 (new runs) | Mem0 OSS (study-1 answers reused; new runs only for supplements) | Steroid 0.4.2 (study-1 answers reused) |
|---|---|---|---|
| Version | v0.4.4, release asset `steroid-macos-arm64` sha256 `b9a4c98d97d70f33c2644a961e798b68cc9e2e766b83a6ae5da75e997536c6af`; model pack `models-v1` macOS arm64 sha256 `ae8002a216d7a95a5767bbe08aef353b2479f5196fb40904648538bb9dd28001` | as study 1: `mem0ai==2.2.1`, harness `4b61c5d` + patches, same Qdrant digest, same store | v0.4.2 sha256 `66c0577b…a08f` |
| Selection | Step 0: keyword (SQLite FTS5) + gte-modernbert vectors (PCA-256 int8) fused by RRF, gte-reranker on the top 20 (pinned `STEROID_STEP0_RERANK=on`), top 10 turns; no LLM | Mem0 search top_k=200 | LLM Step 1 on gpt-4o |
| Answer | Step 3 on gpt-4o through OpenCode (unchanged from 0.4.2) | gpt-4o, Mem0's answer prompt | gpt-4o through OpenCode |
| Judge | section 6, all three answer sets judged in ONE batch | same | same |

Disclosed differences and choices:
- (a) 0.4.4 has **no "nothing found" score floor**: unanswerable questions rely on the answer model (gpt-4o) saying the information is not available.
- (b) One date per session, as study 1. 0.4.4 dates a session by its last conversational message; 0.4.2 (and Mem0's header) used the transcript's last record. Measured in Step A: 9 of 240 test sessions get a date 1-3 days earlier under 0.4.4, every one inside its session's UTC span, which is what the date rule scores (section 6), so scoring is unaffected. The 9 sessions are listed in `results/s2_prep.json`.
- (c) 0.4.4 reads each turn live from the agents' own transcript files. The sandboxes hold byte-identical copies of study 1's placed transcripts (same mtimes).
- (d) Mem0 and 0.4.2 answers were produced on 2026-12-03 (study 1) and are not re-run; only their judging is repeated (section 6).
- (e) The Step-0 design was developed and tuned by Steroid's team on **non-test questions from the same 8 projects' histories** (different conversation
  windows; dev, spare and rehearsal questions). The team never saw the 300 test questions. The evaluator saw them in study 1 and used them only for aggregate
  failure diagnosis (no tuning).
- (f) macOS arm64 only (the full Step-0 path; Macs below macOS 14 get keyword-only selection, not measured here).
- (g) Agent caller for Step 3 is OpenCode with gpt-4o, as study 1. Results are for "Steroid with gpt-4o as the agent model".

## 3. Data
As study 1 (`PREREGISTRATION.md` §3): SWE-chat revision `202b071f…`, 8 test units, 240 sessions, manifest hash `612a0bea…523c8`.
Index check before any study-2 run (`tools/s2_prepare.py` → `results/s2_prep.json`), required for every unit: 0.4.4 indexed exactly the same sessions as
study 1's 0.4.2 index with the same number of turns per session, and every session date inside its transcript's UTC span; keyword rows for every turn; vector coverage 100%; placed transcripts
byte-identical to study 1's apart from the sandbox path, same mtimes; no onnxruntime telemetry store in the sandbox HOME.

## 4. Questions
### 4a. Primary
The 300 study-1 test questions, unchanged (`questions/final_test.jsonl`, sha256 `6d3b5323ad26f4f32d4ed29992792af7623d412548317ebe070546314a93e901`;
per-question hashes in `questions/FINAL_HASHES.json`). Classes as study 1; 40 unanswerable.

### 4b. Supplements (drafted AFTER this registration, sealed: Steroid's team never sees them; each run once)
Drafted by the evaluator with Claude subagents under written rules, validated by script, verified blind by a cross-family AI jury (Claude + Copilot models;
no OpenAI credit), as study 1 §4. Rules fixed here, before the primary runs:
1. **Reworded** (300 × 1 run, both systems): one rewrite of every primary question that keeps its target and gold but avoids the evidence turn's distinctive
   words (target: content-word overlap with the evidence turn below study 1's lowest tertile, 0.56). Check: a blind juror confirms same target and no leaked gold.
2. **Near-miss unanswerable** (60 × 3 runs, both systems): questions about the SAME project, plausible for it, whose answer is absent from its history.
   Stage B verification (blind full-history search, unanimity) is mandatory.
3. **Decision reversed later** (~40 × 1 run, both): a decision made and later changed in the same unit; gold = the final state, with dates.
4. **Multi-session synthesis** (~40 × 1 run, both): answer requires facts from ≥ 2 sessions.
5. **Large single-project unit** (~40 × 3 runs, both): the SWE-chat contributor × project with the most eligible sessions outside the 8 units (≥ 150 if one
   exists; selection by the same eligibility rules, no cap of 30). Mem0 ingests it (new). Classes as primary.
Order: near-miss, reworded, then 3-5. Reporting per supplement: paired difference Steroid − Mem0 with a 95% bootstrap CI; descriptive, no WIN/LOSS words.

## 5. Procedure
- **Step A ($0):** sandboxes, index, checks (section 3).
- **Step B (dry run, ~USD 9):** 60 dev questions × 1 run and the 21 non-test unanswerable questions (dev 9, spare 7, rehearsal 5) × 3 runs, Steroid 0.4.4 only.
  Purpose: pipeline proof, measured $/question, and a forecast of the unanswerable rate without a floor. **Checkpoint:** report to the owner; Step C starts only on
  the owner's go. Only harness crash/integration fixes may follow (logged); nothing changes because of dev accuracy.
- **Freeze** (`FREEZE-2.md`) after Step B: binary, pack, harness commit, env, question hashes.
- **Step C (primary):** 300 × 3 runs, batches of 100, spend check before every question and every batch. Then one judging batch (section 6).
- Supplements as section 4b, each after its own verification, under the same freeze rules.
- Infrastructure failures (provider errors, rate limits, zero-token caller timeouts) are retried and logged; a 600 s timeout or an unanswered run counts as
  incorrect; a run that used a selection fallback counts as it happened and is reported. No result is rerun because of its content.
- **Hard spend cap USD 250 for study 2** (OpenAI API; ledgers and sandboxes named `s2*`), enforced by the harness before every question.

## 6. Scoring and decision rule
Scoring as study 1 §6 (date questions by rule within the evidence session's UTC span; others by the gpt-4o judge with the frozen prompt and answerable/unanswerable
notes; `asked_on` 2026-12-02 unchanged). **All three answer sets (0.4.4 new; Mem0 and 0.4.2 from study 1) are judged in the same batch**, so judge drift since
2026-12-03 cannot move the comparison. Study 1's original judgements are kept and reported as a sensitivity check.
Per question: mean PASS over 3 runs, all 300 questions including the 40 unanswerable. Paired difference by question; 95% CI by percentile bootstrap
(10,000 resamples, seed 20261207).

**H1, Steroid 0.4.4 − Mem0:**
- **WIN:** CI entirely above 0 AND point difference ≥ 5 points AND Steroid 0.4.4's unanswerable accuracy ≥ 90% (40 questions × 3 runs).
- **WIN on accuracy, fails the unanswerable floor:** the first two hold, the floor does not. Reported in those words; never called a WIN.
- **LOSS:** CI entirely below 0.
- **TIE:** otherwise.
- Sensitivity: the same rule on study 1's original Mem0 judgements. If the verdict differs, both are reported and the same-batch verdict is the headline.

**H2, Steroid 0.4.4 − Steroid 0.4.2:** "improved" if the CI is entirely above 0; "regressed" if entirely below; otherwise "no clear change". Point and CI always shown.

Secondary (descriptive, no claims): per class, per unit, per agent; unanswerable accuracy (primary and near-miss) for both systems; answer-side $/question, tokens,
latency p50/p95; Step-0 diagnostics (fallback rate and reasons, dense candidates used, reranker on, selection time); index size per turn.
Judge audit as study 1: blind 20% sample of the new answers re-graded by the cross-family Copilot panel; agreement reported.

## 7. Sentences decided in advance
Headline subject is always "Steroid 0.4.4 with gpt-4o as the agent model".
- WIN: "On 300 questions about real developer coding sessions (SWE-chat), Steroid 0.4.4 answered N% correctly vs M% for Mem0 (open source, its own benchmark
  harness), same answer model and judge (gpt-4o). Difference D points (95% CI a-b), with U% correct on questions that have no answer."
- WIN on accuracy, fails the floor: "Steroid 0.4.4 answered more questions correctly than Mem0 (N% vs M%, D points, CI a-b), but said 'not found' correctly on only
  U% of questions with no answer, below our pre-set 90% bar."
- TIE: "Steroid 0.4.4 matched Mem0's accuracy on real coding sessions (N% vs M%, within the margin of error)."
- LOSS: "Mem0 still scored higher (M% vs N%)." Accuracy is then not the headline.
- H2: "Compared with 0.4.2 on the same questions: D points (CI a-b)."
Never say: "#1", "SOTA", "most accurate", "X times better", "independent", anything about Mem0's hosted platform, "Mem0 can't …" unless verified, or any accuracy for
Claude callers (not measured). Always say: coding-agent sessions only; questions written with AI and verified by AI; the questions were reused from study 1;
Step 0 was tuned on non-test questions from the same projects; Mem0's answers date from 2026-12-03.

## 8. Allowed changes, deviations, errata
Before the freeze: harness crash/integration fixes only, each logged in `DEVIATIONS-2.md` with a public commit. No change to either system, the questions or the
scoring because of any accuracy number. After the freeze: none. Errata after publication are public and dated.

## 9. Known limitations
Reused test questions (seen by the evaluator, public if study 1 is published first; disclosed); small haystacks (30 sessions; the large-unit supplement addresses
it); Mem0 answers four days older than Steroid's (same version and store); no floor in 0.4.4; LLM judge (AI-audited); questions written and verified with AI; evidence
mostly Claude Code; one machine (Apple M4 Max), reranker pinned on.

## 10. Commitments (as study 1)
1. The result is published whatever it is. 2. If Steroid does not win, accuracy is not the headline. 3. The test split runs once on the frozen build; no tuning on it.
