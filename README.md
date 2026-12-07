# steroid-recall-bench

A pre-registered benchmark of **conversation-history recall on real coding-agent sessions**: [Steroid](https://github.com/steroidkit/releases)
(the CLI's `recall_memory` MCP tool) against **Mem0 open source**, on the [SWE-chat](https://huggingface.co/datasets/SALT-NLP/SWE-chat) dataset (ODC-BY).
Everything needed to check or re-run it is here: pinned configs, the harness, the questions, every answer and verdict, and the analysis.

- **[Latest result: Steroid 0.4.4](#latest-result-steroid-044-study-2-2026-12-07)**
- **[Run it yourself (on your Steroid version)](#run-it-yourself)**
- [Repository map](#repository-map) · [Studies and their records](#studies-and-their-records)

---

## Latest result: Steroid 0.4.4 (study 2, 2026-12-07)

![Pre-registered result and key numbers](docs/assets/0.4.4/headline.png)

**Pre-registered decision: "WIN on accuracy, fails the unanswerable floor."** On the same 300 test questions as study 1, Steroid 0.4.4 (with gpt-4o as
the agent model) answered **78.7%** correctly vs **55.2%** for Mem0 OSS: **+23.4 points, 95% CI [+17.6, +29.4]**. Against the previous release, 0.4.2, it
gained **+43.0 points [+36.9, +49.1]**. But on the 40 questions whose right answer is "this was never discussed", it said so only **57.5%** of the time,
below the 90% bar fixed before the run (Mem0 83.3%, 0.4.2 95.0%).

| 300 test questions × 3 runs | Steroid 0.4.4 | Mem0 OSS | Steroid 0.4.2 |
|---|---|---|---|
| **Accuracy, all questions** (95% CI) | **78.7%** (75.0–82.2) | 55.2% (49.8–60.6) | 35.7% (31.1–40.2) |
| Answerable questions only (260) | 81.9% | 50.9% | 26.5% |
| Said "not found" on questions with no answer (40) | 57.5% | 83.3% | **95.0%** |
| Files changed ("which file did we edit…", 83) | 80.7% | 28.9% | 18.9% |
| Picked the session that held the answer | 98.5% | – | 36.7% |
| Latency, median / 95th percentile | 6 s / 23 s | 5 s / 12 s | 7 s / 24 s |
| Answer cost per question (gpt-4o list price) | $0.065 | $0.025 | $0.054 |
| Building the memory | no LLM | 5,328 LLM calls, $6.41 (one-off) | no LLM |

![Answer accuracy, all 300 questions](docs/assets/0.4.4/accuracy_overall.png)
![Accuracy by type of question](docs/assets/0.4.4/accuracy_by_type.png)
![Steroid 0.4.4 minus Mem0 by question type](docs/assets/0.4.4/difference_vs_mem0.png)
![Steroid 0.4.4 minus Steroid 0.4.2 by question type](docs/assets/0.4.4/difference_vs_0.4.2.png)
![Why 0.4.4 gained](docs/assets/0.4.4/why_it_gained.png)
![The weak spot: saying not found](docs/assets/0.4.4/not_found_floor.png)
![Accuracy by developer history](docs/assets/0.4.4/accuracy_by_history.png)

**Why it gained.** 0.4.4 replaced the LLM that picked sessions from their titles with keyword search, on-device embeddings and a reranker over the full
turn text (no LLM call). It now finds the session holding the answer in 98.5% of answerable runs (0.4.2: 36.7%).
**Where it is weak.** It always hands the answer model ten past turns, and 0.4.4 has no score cut-off for "nothing relevant found", so on questions about
things never discussed gpt-4o often summarised nearby context instead of declining.
**Why it costs more per question.** One answer call with ~26k tokens of raw conversation (ten whole turns), little of it cacheable. 0.4.2 often stopped
before answering because it found nothing; Mem0 sends ~13k tokens of short extracted facts, about two thirds served from OpenAI's prompt cache.

**Can the judge be trusted?** A blind 20% sample of the judged 0.4.4 answers (155) was re-graded by a GPT, Gemini and Kimi panel: 94.2% agreement
(study 1: 94.5%), panel pass rate 80.0% vs judge 76.8%. Re-judging study 1's answers in the same batch gave Mem0 55.2% (study 1: 56.1%) and 0.4.2 35.7% (35.3%).

**Read with these in mind.** The 300 questions are reused from study 1 (seen by the evaluator for aggregate failure diagnosis only; Steroid's team never
saw them). 0.4.4's selection step was tuned on other, non-test questions from the same eight projects. Mem0's and 0.4.2's answers come from study 1
(2026-12-03, same versions, re-judged here). Coding-agent sessions only, 8 developers × 30 sessions, mostly Claude Code; one machine (Apple M4 Max);
gpt-4o as the agent model only. Questions were written with AI assistance and verified by AI models.

Full page with interactive charts and tables: [`results/0.4.4/RESULTS.html`](results/0.4.4/RESULTS.html) (download it and open it in a browser) ·
write-up: [`results/0.4.4/RESULTS.md`](results/0.4.4/RESULTS.md) · earlier study (0.4.2, LOSS 35.3% vs 56.1%): [`results/0.4.2/`](results/0.4.2/).
OpenAI spend: study 2 USD 83.30; both studies USD 195.67.

---

## Run it yourself

This re-runs the study-2 pipeline on **the Steroid build installed on your machine** and compares it with our published Mem0 and Steroid 0.4.2 answers
on the same 300 questions, judged together with yours in one batch. You do not need to re-run Mem0 (optional, see the end).

### What you need
| | Notes |
|---|---|
| macOS on Apple silicon | What the study used. Linux should work but is untested. Steroid's full search needs macOS 14+ (older Macs get keyword-only search, which the readiness check rejects). |
| Python 3.12, Git | |
| [Steroid CLI](https://github.com/steroidkit/releases) and its model pack | `curl -fsSL https://raw.githubusercontent.com/steroidkit/releases/main/install.sh \| sh`, then `steroid models install`; `steroid models status` should say "keywords + on-device models". |
| [OpenCode](https://opencode.ai) CLI | Steroid writes its answer through the agent CLI that calls it; the study used OpenCode v2.3.0 with `openai/gpt-4o`. The harness pins the model inside each sandbox and never touches your own OpenCode config. |
| OpenAI API key | A paid tier: a test run makes ~900 gpt-4o calls of ~26k tokens. The free/credit-only tier's 10k tokens-per-minute limit is too low. |
| Hugging Face token | To download the 258 SWE-chat transcripts the study uses (accept the dataset's terms on its page first). |
| Mem0's benchmark harness | Needed even for Steroid-only runs: the judge uses Mem0's own judge prompt and client (step 2). |
| GitHub Copilot CLI (optional) | Only for the blind judge audit. |

### Environment variables
| Variable | Required | What it is |
|---|---|---|
| `OPENAI_API_KEY` | yes | Your OpenAI key (or put it in a file and set `BENCH_OPENAI_KEY_FILE`). Passed only to the sandboxed agent CLI and the judge; never written to results. |
| `HF_TOKEN` | yes, for the download | Your Hugging Face token (or `BENCH_HF_TOKEN_FILE`). |
| `BENCH_DATA_ROOT` | recommended | Folder for transcripts, sandboxes, spend ledgers and third-party code (default: `../steroid-recall-bench-data` next to this repo). Needs a few GB. |
| `BENCH_STEROID_BIN` | yes | The Steroid binary to test, e.g. `$HOME/.steroid/bin/steroid`. |
| `BENCH_MODEL_PACK` | yes | Its model pack, e.g. `$HOME/.steroid/models/1`. Without it Steroid falls back to keyword-only search and the readiness check stops the run. |
| `BENCH_OPENCODE` | yes | The OpenCode binary, e.g. `$(command -v opencode)`. |
| `BENCH_PHASE` | yes | A name for your run, starting with `s2`, e.g. `s2mine`. Results go to `results/<phase>/`. (`s2test` is our published 0.4.4 run; do not reuse it.) |
| `BENCH_PY` | recommended | The Python the scripts use (e.g. your venv's `python`; default `python3`). |
| `BENCH_CAP_USD` | optional | Hard spend stop across all your `s2*` runs (default 250). |
| `BENCH_RERANK` | optional | Steroid's reranker: `on` (default, as in the study), `off` or `auto`. |
| `BENCH_SWE_CHAT`, `BENCH_MEM0_HARNESS`, `BENCH_QVERIFY_DIR` | optional | Override the default locations under `BENCH_DATA_ROOT`. |

Example (put it in a file you `source`):
```sh
export OPENAI_API_KEY=...            # your key
export HF_TOKEN=...                  # your Hugging Face token
export BENCH_DATA_ROOT="$HOME/steroid-recall-bench-data"
export BENCH_STEROID_BIN="$HOME/.steroid/bin/steroid"
export BENCH_MODEL_PACK="$HOME/.steroid/models/1"
export BENCH_OPENCODE="$(command -v opencode)"
export BENCH_PHASE=s2mine
export BENCH_CAP_USD=120
```

### Steps
```sh
# 1. Code and Python environment
git clone https://github.com/steroidkit/steroid-recall-bench.git && cd steroid-recall-bench
python3.12 -m venv .venv && . .venv/bin/activate && pip install -r requirements-bench.txt
export BENCH_PY="$PWD/.venv/bin/python"

# 2. Mem0's benchmark harness at the pinned commit, with our published compatibility patch
#    (mem0-harness-compat-2.2.1.patch already includes the mem0ai==2.2.1 pin; apply it alone. Result = byte-identical to the study's harness.)
mkdir -p "$BENCH_DATA_ROOT/third_party"
git clone https://github.com/mem0ai/memory-benchmarks "$BENCH_DATA_ROOT/third_party/memory-benchmarks"
(cd "$BENCH_DATA_ROOT/third_party/memory-benchmarks" && git checkout 4b61c5d && git apply "$OLDPWD"/phase0/patches/mem0-harness-compat-2.2.1.patch)
python -m pytest -q tests                      # 50 tests, no network, no cost

# 3. The 258 transcripts (8 study histories + 2 rehearsal histories), pinned to dataset revision 202b071f
python -m harness.corpus download && git diff --exit-code corpus/manifest.json   # no diff = every file's sha256 matches the study's

# 4. Check your Steroid ($0, roughly 30 min): one sandbox per history, indexed by YOUR binary, then verified against the study's
#    index (same sessions and turn counts, every session date inside its session, keyword index and vectors at 100%)
python -m tools.s2_prepare                     # writes results/s2_prep.json; every unit must print READY

# 5. Dry run on non-test questions (about USD 10): the 60 dev questions once + 21 unanswerable questions three times
tools/run_s2_dryrun.sh                         # phases ${BENCH_PHASE}dev and ${BENCH_PHASE}neg; reports in results/<phase>/report.md

# 6. The test (about USD 75-90, ~1.5 h): 300 questions x 3 runs, then ONE judging batch with our published Mem0 and 0.4.2 answers,
#    then the pre-registered analysis (H1 vs Mem0 with the 90% "not found" floor, H2 vs 0.4.2)
tools/run_s2_test.sh
cat results/$BENCH_PHASE/analysis.md
```
`tools/run_s2_test.sh` starts its own spend-logging proxy (port 8899) for the judge, checks the cap before every question and stops before going over.
Every call's tokens and cost are recorded (OpenCode's own database in each sandbox for Steroid; the proxy's ledger for the judge).

Optional:
- **Judge audit** (GitHub Copilot; no OpenAI cost): `python -m tools.s2_audit prep`; then for each model in `gpt-6.1-sol gemini-4-argon kimi-k3` and each
  chunk in `$BENCH_DATA_ROOT/qverify/judge/in_audit-$BENCH_PHASE/`, run `tools/copilot_judge.sh <model> <chunk> audit-$BENCH_PHASE-<model>`;
  then `python -m tools.s2_audit collect`.
- **Re-run Mem0 instead of reusing our answers**: `docker compose up -d` in the Mem0 harness folder (Mem0 server on `http://localhost:8890`, see
  `configs/bench.yaml`; add a `docker-compose.override.yml` setting `OPENAI_BASE_URL=http://host.docker.internal:8899/v1` for the `mem0` service so its
  calls are logged), then `python -m harness.pipeline run --phase <name> --split test --questions questions/final_test.jsonl --runs 3 --arms mem0`.
  The one-off ingest of the 8 histories costs about USD 6.4.

### Good to know
- **Sandboxed.** Each history gets its own HOME (`$BENCH_DATA_ROOT/sbx/s2/<unit>`), `TZ=UTC`, Steroid telemetry and auto-update off, onnxruntime
  telemetry off, and a marker that stops the MCP server from (re)registering Steroid's background service. Your real `~/.steroid`, agent configs and
  services are not used.
- **Fair to your build.** If your Steroid version indexes differently (a new reader, different session dates), step 4 shows exactly what differs from the
  study's index before you spend anything.
- **Cost drivers.** Steroid's answer step dominates (about $0.065 per question for 0.4.4); judging is about $0.006 per answer.
- **Do not tune on the test questions.** They are public now; a result only means something if nothing was chosen by looking at them.

---

## Repository map
- `harness/`: the pipeline. Corpus selection and download (`corpus.py`), session normaliser and native placement (`render.py`), the Steroid runner
  (`steroid_run.py`: sandboxes, readiness gate, MCP calls, per-call cost), the Mem0 runner (`mem0_run.py`), the judge (`judge.py`), statistics
  (`stats.py`), the orchestrator (`pipeline.py`), study-2 same-batch judging (`s2_judge.py`), analyses (`analyze.py`, `s2_analyze.py`) and page data
  (`report_data.py`, `s2_report_data.py`).
- `tools/`: run scripts (`run_s2_dryrun.sh`, `run_s2_test.sh`, study 1's `run_test.sh`), `s2_prepare.py` (index check), `s2_audit.py` and
  `copilot_judge.sh` (judge audit), `render_results.py` and `readme_charts.py` (results page and the images above), question-verification jurors.
- `configs/bench.yaml`: every pin (binary hashes, dataset revision, models, seeds, caps). Environment variables override paths only.
- `corpus/manifest.json` (the selected sessions, with the sha256 of each transcript) and `corpus/index_reference.json` (study 1's verified index, used by
  the readiness check).
- `questions/`: `final_test.jsonl` (300), `final_dev.jsonl` (60), the study-2 dry-run sets (`s2_*.jsonl`), `FINAL_HASHES.json`, and the AI jury's
  verification records.
- `results/`: one folder per release (`0.4.2/`, `0.4.4/`: page, write-up, report data, analysis, audit; see `results/README.md`) and the raw per-phase
  answers and verdicts (`test/`, `dev/`, `s2test/`, `s2dev/`, `s2neg/`, ...).
- `report/`: page templates. `docs/assets/`: the images in this README. `phase0/`: the spend-logging proxy and the Mem0 compatibility patches.
  `tests/`: unit tests. `requirements-bench.txt`: the exact Python environment that produced the results.

## Studies and their records
| Study | Build | Pre-registration | Freeze | Deviations | Result |
|---|---|---|---|---|---|
| 1 (2026-12-03) | Steroid 0.4.2 (sha256 `66c0577b…`) | `PREREGISTRATION.md` | `FREEZE.md` | `DEVIATIONS.md` (D1–D5) | LOSS: 35.3% vs Mem0 56.1% (`results/0.4.2/`) |
| 2 (2026-12-07) | Steroid 0.4.4 (sha256 `b9a4c98d…`), model pack `ae8002a2…` | `PREREGISTRATION-2.md` | `FREEZE-2.md` | `DEVIATIONS-2.md` (S2-D1–D3) | WIN on accuracy, fails the unanswerable floor: 78.7% vs 55.2% (`results/0.4.4/`) |

The test questions match the hashes committed before study 1 (`questions/FINAL_HASHES.json`: the file hash and one sha256 per question over
`question||gold`). Study 2's registered supplements (reworded questions, same-project unanswerable questions, decision-reversed, multi-session, one
large history) have not been run yet.

## Licences
Dataset: SWE-chat, ODC-BY (SALT-NLP). Mem0's harness: Apache-2.0. No licence has been chosen for this repository's code yet.
