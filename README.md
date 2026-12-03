# steroid-recall-bench

Evaluation harness for conversation-history recall on real coding-agent sessions: **Steroid (public v0.4.2)** against **Mem0 open source**, using the
[SWE-chat](https://huggingface.co/datasets/SALT-NLP/SWE-chat) dataset (ODC-BY).

**Status: pre-registered (see `PREREGISTRATION.md`); no results yet.** The test questions are private until the results are published; their hashes are in
`questions/FINAL_HASHES.json` so anyone can check that they were not changed. Deviations from the plan are logged in `DEVIATIONS.md`.

## What is here
- `harness/` the pipeline: deterministic corpus selection (`corpus.py`), session normaliser (`render.py`), the Steroid runner (`steroid_run.py`),
  the Mem0 runner (`mem0_run.py`, using Mem0's own client and prompts), one judge for both arms (`judge.py`), statistics (`stats.py`),
  the orchestrator (`pipeline.py`) and question tooling (`qgen_windows.py`, `qgen_validate.py`).
- `configs/bench.yaml` every pin: binary hash, dataset revision, model names, seeds, selection rules, budget caps.
- `corpus/manifest.json` the selected sessions (ids, agents, dates, sha256 of each raw transcript).
- `phase0/patches/` the small changes needed to run Mem0's benchmark harness against the current `mem0ai` release.
- `phase0/openai_logging_proxy.py` a proxy that records every OpenAI call (tokens and list-price cost) so spend is measured, not estimated.
- `tests/` unit tests (`pytest`).

## Design in one paragraph
Each unit is one contributor's history of one project. Steroid reads the raw transcripts placed in each agent's native store inside a sandbox home, and answers
over MCP like a real agent. Mem0 ingests the same sessions as message pairs and answers with its own prompt. Both use gpt-4o for the answer and the same gpt-4o
judge. Every call is tagged and costed, a hard spend cap stops the run, and every result is saved as JSONL.

## Not included
Raw transcripts (download them from the dataset), API keys, run sandboxes and outputs. Questions and results are held until the pre-registration is public.
No licence has been chosen yet.
