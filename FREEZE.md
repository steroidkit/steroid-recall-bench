# Freeze (gate G1), 2026-12-03T12:57Z, approved by the owner

Everything below is fixed for the test run. Nothing changes until the results are published (PREREGISTRATION.md section 8).

| Artifact | Frozen value |
|---|---|
| Steroid binary | v0.4.2 `steroid-macos-arm64` sha256 `66c0577b26d9910376a1a0490dc6e96e0521707033a71102ff6596e07826a08f` |
| Test questions | `questions/final_test.jsonl` sha256 `6d3b5323ad26f4f32d4ed29992792af7623d412548317ebe070546314a93e901` (published in `questions/FINAL_HASHES.json` at `03baac9`) |
| Harness | commit `9be14a4432a2ad1186576e6cd3046e39d0de6521` (includes deviations D1-D4) |
| Config | `configs/bench.yaml` sha256 `4d023e260b8eb2b12737cd65e5b66def4096edc67cf7dac2c7d68ff9381629c4` |
| Corpus | manifest hash `612a0beac3d162e544cdebb81375a9edb93a59fa1414983c0e1c37cc721523c8` |
| Mem0 store | single store ingested during dev: 5328 adds, 0 failed (mem0ai 2.2.1 + the 2 published patches, Qdrant pinned by digest) |
| Models | answer gpt-4o (both arms), judge gpt-4o, Mem0 extraction gpt-4o-mini + text-embedding-3-small |
| Run plan | 300 questions x 3 runs per arm, 3 batches of 100 (`tools/run_test.sh`), spend check before each batch, hard cap USD 300 |
