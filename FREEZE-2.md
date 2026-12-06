# Freeze record, study 2 (gate before the primary)
Frozen 2026-12-07 after the dry run (Step B) and the owner's decision **(A): run the primary now on 0.4.4 as registered** (no change to the build,
the questions or the scoring because of the dry-run numbers). From this commit on, nothing below changes until the primary and its judging are done.

| Item | Pin |
|---|---|
| Steroid | v0.4.4 release asset `steroid-macos-arm64`, sha256 `b9a4c98d97d70f33c2644a961e798b68cc9e2e766b83a6ae5da75e997536c6af` |
| Model pack | `models-v1` `steroid-models-1-py312-macos-arm64.tar.gz`, sha256 `ae8002a216d7a95a5767bbe08aef353b2479f5196fb40904648538bb9dd28001` (extracted read-only) |
| Agent caller | OpenCode v2.3.0, pinned copy sha256 `9f3147cae4ca323827d3ca39451b0d3431b2906e79a08e9b09d1eb34bb703f52` (same binary as study 1), model `openai/gpt-4o` |
| Answer / judge model | gpt-4o; the API resolved `gpt-4o-2024-08-06` for the judge in study 1 and in the study-2 dry run |
| Env per sandbox | HOME = sandbox, `TZ=UTC`, `STEROID_MODEL_PACK=<pack>`, `STEROID_MODEL_PACK_AUTO=0`, `STEROID_STEP0_RERANK=on`, `STEROID_DAEMON_PROCESS=1`, `ORT_DISABLE_TELEMETRY=1`, `STEROID_TELEMETRY_DISABLED=1`, `DO_NOT_TRACK=1`, `STEROID_DISABLE_AUTOUPDATE=1`, `STEROID_EVICT_INPROCESS_SESSIONS=0` |
| Sandboxes | `sbx/s2/<unit>`: readiness gate passed for all 10 units (`results/s2_prep.json`, kept with the results) |
| Questions | `questions/final_test.jsonl` sha256 `6d3b5323ad26f4f32d4ed29992792af7623d412548317ebe070546314a93e901` (as study 1); batches 1-3: `e5e8cda6…18503`, `a2a4e9ac…afba07`, `f8a8f1a0…8d832` |
| Harness | this commit; MCP client `mcp==1.26.0`; runner `tools/run_s2_test.sh` (3 batches × 100 questions × 3 runs, concurrency 3, answers only), then `harness.s2_judge` (one batch, all three answer sets), then `harness.s2_analyze` |
| Reused answers | Mem0 and Steroid 0.4.2: `results/test/{mem0,steroid}_*_r{0,1,2}.jsonl` from study 1 (900 each, 0 failed), unchanged |
| Spend | study-2 cap USD 250 checked before every question and batch; spend at freeze USD 9.98 |

Dry-run results (Step B, for the record; not used to change anything): dev answerable 42/51; the 21 non-test unanswerable questions answered "not found"
in 40/63 runs; $0.073 per question; no failures or fallbacks. Report: kept with the results.
