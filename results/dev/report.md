# Report: phase `dev`

| arm | asked | failures | accuracy | p50 s | p95 s | answer-side $/q | input tokens/q | model calls/q | judge $/q |
|---|---|---|---|---|---|---|---|---|---|
| steroid | 60 | 0 | 0.37 (n=60) | 9 | 70 | $0.0705 | 24512 | 2.0 | $0.0046 |
| mem0 | 60 | 0 | 0.43 (n=60) | 4 | 14 | $0.0344 | 13050 | 1.8 | $0.0049 |

## Per class
| class | steroid | mem0 |
|---|---|---|
| decision | 0.50 (n=14) | 0.57 (n=14) |
| fact | 0.29 (n=14) | 0.29 (n=14) |
| temporal | 0.25 (n=8) | 0.75 (n=8) |
| tool-input | 0.07 (n=15) | 0.13 (n=15) |
| unanswerable | 0.89 (n=9) | 0.67 (n=9) |

Mem0 ingest this phase: 5328 adds, 21059 memories, 0 failed, $6.4060 ($0.00120/add).

## Projection for the full test (300 questions x 3 runs, both arms) [est. from this phase's means]
- Steroid: $68  |  Mem0 questions: $35  |  Mem0 ingest (5328 adds): $6
- **Projected test total: $109**  (+ dev 60q ~$7, rehearsal, contingency)
- Spend to date (all phases): $31.87 of $300 hard cap

## Per question
| key | gold | steroid | mem0 |
|---|---|---|---|
| cipher-box:001 (tool-input) | tests/load/baselines/staging-sustained-load.json | FAIL | FAIL |
| cipher-box:013 (tool-input) | .planning/codebase/ARCHITECTURE.md | FAIL | FAIL |
| cipher-box:026 (decision) | Both introduce their own version concept, ROOT_FORMAT_VERSIO | FAIL | FAIL |
| cipher-box:029 (decision) | The browser test mostly measures Playwright/Chromium overhea | PASS | PASS |
| cipher-box:038 (fact) | PR #210, with two commits: the MFA auth flow fix and the MFA | PASS | FAIL |
| cipher-box:043 (fact) | Branch v1 from main and tag it v1-freeze. | FAIL | FAIL |
| cipher-box:051 (temporal) | 2026-07-12: it was reclassified from likely pre-existing to  | FAIL | PASS |
| cipher-box:054 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | PASS |
| cipher-box:062 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | PASS |
| cli-computermo:004 (tool-input) | cmd/entire/cli/attach.go (the test in integration_test/attac | FAIL | PASS |
| cli-computermo:010 (tool-input) | cmd/entire/cli/agentimport/factory.go (with factory_test.go; | FAIL | FAIL |
| cli-computermo:025 (decision) | codex/dual-write-checkpoints-v2-20260428 | FAIL | FAIL |
| cli-computermo:026 (decision) | migrate-perf recorded `dev`, while the other repo (entiredb) | PASS | FAIL |
| cli-computermo:034 (fact) | computeCompactOffset(...), giving the compact-domain equival | PASS | FAIL |
| cli-computermo:038 (fact) | refs/entire/checkpoints/v2/main and refs/entire/checkpoints/ | FAIL | FAIL |
| cli-computermo:048 (temporal) | 2026-05-07: the /main flush was coupled to the /full boundar | FAIL | PASS |
| cli-computermo:059 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | FAIL |
| cli-peyton:000 (tool-input) | docs/superpowers/plans/2026-04-20-entire-review.md | PASS | FAIL |
| cli-peyton:009 (tool-input) | test-commit.md | FAIL | FAIL |
| cli-peyton:028 (decision) | Use the ref backend: add a new ref per commit sha pointing a | FAIL | FAIL |
| cli-peyton:030 (decision) | Since nothing was merged, users' first view of recap would s | FAIL | PASS |
| cli-peyton:041 (fact) | Added a real `labs session` namespace with alias `sessions`  | PASS | FAIL |
| cli-peyton:044 (fact) | Four bug-fix commits, without proportional gain. | FAIL | FAIL |
| cli-peyton:050 (temporal) | 2026-05-13: recommended removing built-in Application ID / C | PASS | PASS |
| cli-peyton:063 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | PASS |
| cli-pfleidi:000 (tool-input) | cmd/entire/cli/strategy/checkpoint_remote.go | FAIL | FAIL |
| cli-pfleidi:015 (tool-input) | cmd/entire/cli/resume.go and cmd/entire/cli/resume_test.go | FAIL | FAIL |
| cli-pfleidi:021 (decision) | Because the running binary did not yet include the fix; the  | FAIL | PASS |
| cli-pfleidi:022 (decision) | The review looked at the committed branch (HEAD), which stil | PASS | PASS |
| cli-pfleidi:039 (fact) | 28556048126 | FAIL | FAIL |
| cli-pfleidi:042 (fact) | It suggested rewording 'flock-based' to cross-process or OS  | FAIL | PASS |
| cli-pfleidi:051 (temporal) | 2026-07-01: draft PR #1594 was created for the goconst lint  | FAIL | PASS |
| cli-pfleidi:063 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | FAIL |
| code-insights:013 (tool-input) | The four hookify rules: .claude/hookify.block-local-merge-to | FAIL | PASS |
| code-insights:015 (tool-input) | server/src/llm/providers/ollama.ts | FAIL | FAIL |
| code-insights:020 (decision) | Auto-detect Ollama: probe localhost:11434/api/tags and, if i | FAIL | PASS |
| code-insights:021 (decision) | captureError fired on every failed analysis result, though t | PASS | PASS |
| code-insights:042 (fact) | About 250 lines. | FAIL | FAIL |
| code-insights:045 (fact) | feature/dispatch-discoverability-inline-write-about-this, me | PASS | PASS |
| code-insights:051 (temporal) | 2026-03-03: Tier 3 and Tier 4 needed updates; Tiers 1 and 2  | FAIL | FAIL |
| code-insights:055 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | PASS |
| dataq:004 (tool-input) | backend/app/datasources/base.py (the Protocol), with adapter | FAIL | FAIL |
| dataq:007 (tool-input) | backend/app/services/run_dispatch.py | FAIL | FAIL |
| dataq:025 (decision) | On the check, not the suite: check-level engine (default 'gx | PASS | PASS |
| dataq:031 (decision) | They failed the typecheck-deps-sync gate: Dependabot bumps b | FAIL | FAIL |
| dataq:038 (fact) | main is squash-merge only, so every PR collapses to one comm | FAIL | PASS |
| dataq:044 (fact) | The generated random_password.airflow_admin in Terraform sta | FAIL | FAIL |
| dataq:052 (temporal) | 2026-08-21: the held docs snapshot content landed on main vi | FAIL | PASS |
| dataq:055 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | PASS |
| lock-code-manager:009 (tool-input) | ts/lock-codes-card.styles.ts | FAIL | FAIL |
| lock-code-manager:016 (tool-input) | custom_components/lock_code_manager/providers/matter.py (tes | FAIL | FAIL |
| lock-code-manager:027 (decision) | Three honest states: a configured-PIN proxy (managed and in  | PASS | FAIL |
| lock-code-manager:042 (fact) | async_get_users (sets Credential.slot from the Matter creden | FAIL | FAIL |
| lock-code-manager:047 (temporal) | 2026-06-10: suggested PR sequence for the lcm:{slot}:{displa | PASS | PASS |
| lock-code-manager:060 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | FAIL |
| right-agent:006 (tool-input) | crates/right-dashboard/frontend/src/components/charts/tokenB | FAIL | FAIL |
| right-agent:023 (decision) | Its bump follows SemVer's 0.x rule (breaking only bumps to 0 | PASS | PASS |
| right-agent:033 (fact) | Each chip is one learning event, so a skill edited 7 times ( | FAIL | PASS |
| right-agent:052 (temporal) | 2026-05-30, before starting the sandbox backend graceful-deg | FAIL | FAIL |
| right-agent:059 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL | PASS |