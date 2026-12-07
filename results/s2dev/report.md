# Report: phase `s2dev`

| arm | asked | failures | accuracy | p50 s | p95 s | answer-side $/q | input tokens/q | model calls/q | judge $/q |
|---|---|---|---|---|---|---|---|---|---|
| steroid | 60 | 0 | 0.78 (n=60) | 7 | 14 | $0.0739 | 28323 | 1.0 | $0.0060 |

## Per class
| class | steroid |
|---|---|
| decision | 0.79 (n=14) |
| fact | 0.79 (n=14) |
| temporal | 0.88 (n=8) |
| tool-input | 0.87 (n=15) |
| unanswerable | 0.56 (n=9) |

Mem0 ingest this phase: 5644 adds, 22406 memories, 0 failed, $0.0000 ($0.00000/add).

## Projection for the full test (300 questions x 3 runs, both arms) [est. from this phase's means]
- Steroid: $72  |  Mem0 questions: $0  |  Mem0 ingest (5328 adds): $0
- **Projected test total: $72**  (+ dev 60q ~$5, rehearsal, contingency)
- Spend to date (all phases): $117.43; study 2: $5.05 of $250 cap

## Per question
| key | gold | steroid | mem0 |
|---|---|---|---|
| cipher-box:001 (tool-input) | tests/load/baselines/staging-sustained-load.json | FAIL | - |
| cipher-box:013 (tool-input) | .planning/codebase/ARCHITECTURE.md | PASS | - |
| cipher-box:026 (decision) | Both introduce their own version concept, ROOT_FORMAT_VERSIO | FAIL | - |
| cipher-box:029 (decision) | The browser test mostly measures Playwright/Chromium overhea | PASS | - |
| cipher-box:038 (fact) | PR #210, with two commits: the MFA auth flow fix and the MFA | PASS | - |
| cipher-box:043 (fact) | Branch v1 from main and tag it v1-freeze. | PASS | - |
| cipher-box:051 (temporal) | 2026-07-12: it was reclassified from likely pre-existing to  | PASS | - |
| cipher-box:054 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | - |
| cipher-box:062 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | - |
| cli-computermo:004 (tool-input) | cmd/entire/cli/attach.go (the test in integration_test/attac | PASS | - |
| cli-computermo:010 (tool-input) | cmd/entire/cli/agentimport/factory.go (with factory_test.go; | PASS | - |
| cli-computermo:025 (decision) | codex/dual-write-checkpoints-v2-20260428 | PASS | - |
| cli-computermo:026 (decision) | migrate-perf recorded `dev`, while the other repo (entiredb) | PASS | - |
| cli-computermo:034 (fact) | computeCompactOffset(...), giving the compact-domain equival | PASS | - |
| cli-computermo:038 (fact) | refs/entire/checkpoints/v2/main and refs/entire/checkpoints/ | FAIL | - |
| cli-computermo:048 (temporal) | 2026-05-07: the /main flush was coupled to the /full boundar | PASS | - |
| cli-computermo:059 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL | - |
| cli-peyton:000 (tool-input) | docs/superpowers/plans/2026-04-20-entire-review.md | PASS | - |
| cli-peyton:009 (tool-input) | test-commit.md | PASS | - |
| cli-peyton:028 (decision) | Use the ref backend: add a new ref per commit sha pointing a | PASS | - |
| cli-peyton:030 (decision) | Since nothing was merged, users' first view of recap would s | PASS | - |
| cli-peyton:041 (fact) | Added a real `labs session` namespace with alias `sessions`  | FAIL | - |
| cli-peyton:044 (fact) | Four bug-fix commits, without proportional gain. | FAIL | - |
| cli-peyton:050 (temporal) | 2026-05-13: recommended removing built-in Application ID / C | PASS | - |
| cli-peyton:063 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | - |
| cli-pfleidi:000 (tool-input) | cmd/entire/cli/strategy/checkpoint_remote.go | PASS | - |
| cli-pfleidi:015 (tool-input) | cmd/entire/cli/resume.go and cmd/entire/cli/resume_test.go | PASS | - |
| cli-pfleidi:021 (decision) | Because the running binary did not yet include the fix; the  | FAIL | - |
| cli-pfleidi:022 (decision) | The review looked at the committed branch (HEAD), which stil | FAIL | - |
| cli-pfleidi:039 (fact) | 28556048126 | PASS | - |
| cli-pfleidi:042 (fact) | It suggested rewording 'flock-based' to cross-process or OS  | PASS | - |
| cli-pfleidi:051 (temporal) | 2026-07-01: draft PR #1594 was created for the goconst lint  | PASS | - |
| cli-pfleidi:063 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL | - |
| code-insights:013 (tool-input) | The four hookify rules: .claude/hookify.block-local-merge-to | PASS | - |
| code-insights:015 (tool-input) | server/src/llm/providers/ollama.ts | PASS | - |
| code-insights:020 (decision) | Auto-detect Ollama: probe localhost:11434/api/tags and, if i | PASS | - |
| code-insights:021 (decision) | captureError fired on every failed analysis result, though t | PASS | - |
| code-insights:042 (fact) | About 250 lines. | PASS | - |
| code-insights:045 (fact) | feature/dispatch-discoverability-inline-write-about-this, me | PASS | - |
| code-insights:051 (temporal) | 2026-03-03: Tier 3 and Tier 4 needed updates; Tiers 1 and 2  | PASS | - |
| code-insights:055 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | - |
| dataq:004 (tool-input) | backend/app/datasources/base.py (the Protocol), with adapter | PASS | - |
| dataq:007 (tool-input) | backend/app/services/run_dispatch.py | PASS | - |
| dataq:025 (decision) | On the check, not the suite: check-level engine (default 'gx | PASS | - |
| dataq:031 (decision) | They failed the typecheck-deps-sync gate: Dependabot bumps b | PASS | - |
| dataq:038 (fact) | main is squash-merge only, so every PR collapses to one comm | PASS | - |
| dataq:044 (fact) | The generated random_password.airflow_admin in Terraform sta | PASS | - |
| dataq:052 (temporal) | 2026-08-21: the held docs snapshot content landed on main vi | PASS | - |
| dataq:055 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | - |
| lock-code-manager:009 (tool-input) | ts/lock-codes-card.styles.ts | PASS | - |
| lock-code-manager:016 (tool-input) | custom_components/lock_code_manager/providers/matter.py (tes | PASS | - |
| lock-code-manager:027 (decision) | Three honest states: a configured-PIN proxy (managed and in  | PASS | - |
| lock-code-manager:042 (fact) | async_get_users (sets Credential.slot from the Matter creden | PASS | - |
| lock-code-manager:047 (temporal) | 2026-06-10: suggested PR sequence for the lcm:{slot}:{displa | PASS | - |
| lock-code-manager:060 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL | - |
| right-agent:006 (tool-input) | crates/right-dashboard/frontend/src/components/charts/tokenB | FAIL | - |
| right-agent:023 (decision) | Its bump follows SemVer's 0.x rule (breaking only bumps to 0 | PASS | - |
| right-agent:033 (fact) | Each chip is one learning event, so a skill edited 7 times ( | PASS | - |
| right-agent:052 (temporal) | 2026-05-30, before starting the sandbox backend graceful-deg | FAIL | - |
| right-agent:059 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL | - |