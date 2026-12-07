# Report: phase `test`

| arm | asked | failures | accuracy | p50 s | p95 s | answer-side $/q | input tokens/q | model calls/q | judge $/q |
|---|---|---|---|---|---|---|---|---|---|
| steroid | 900 | 0 | 0.35 (n=300) | 7 | 24 | $0.0537 | 9019 | 2.1 | $0.0048 |
| mem0 | 900 | 0 | 0.56 (n=300) | 5 | 12 | $0.0251 | 13096 | 1.8 | $0.0049 |

## Per class
| class | steroid | mem0 |
|---|---|---|
| decision | 0.30 (n=66) | 0.69 (n=66) |
| fact | 0.23 (n=70) | 0.53 (n=70) |
| temporal | 0.40 (n=41) | 0.65 (n=41) |
| tool-input | 0.19 (n=83) | 0.31 (n=83) |
| unanswerable | 0.96 (n=40) | 0.83 (n=40) |

Mem0 ingest this phase: 5644 adds, 22406 memories, 0 failed, $0.3978 ($0.00007/add).

## Projection for the full test (300 questions x 3 runs, both arms) [est. from this phase's means]
- Steroid: $53  |  Mem0 questions: $27  |  Mem0 ingest (5328 adds): $0
- **Projected test total: $80**  (+ dev 60q ~$5, rehearsal, contingency)
- Spend to date (all phases): $112.37 of $300 hard cap

## Per question
| key | gold | steroid | mem0 |
|---|---|---|---|
| cipher-box:000 (tool-input) | .github/workflows/release-gate.yml | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cipher-box:004 (tool-input) | .planning/phases/17-recycle-bin/17-CONTEXT.md | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cipher-box:008 (tool-input) | docker/docker-compose.staging.yml | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cipher-box:010 (tool-input) | .planning/ROADMAP.md and .planning/STATE.md | PASS,FAIL,FAIL | PASS,PASS,PASS |
| cipher-box:011 (tool-input) | apps/api/src/shares/dto/update-item-name.dto.ts | FAIL,FAIL,PASS | PASS,PASS,PASS |
| cipher-box:015 (tool-input) | .planning/phases/50-ipfs-ipns-data-integrity-fixes/50-CONTEX | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cipher-box:017 (tool-input) | .github/workflows/deploy-staging.yml (plus docker/docker-com | PASS,FAIL,FAIL | FAIL,FAIL,FAIL |
| cipher-box:018 (decision) | It was only a local verification artifact: gpg.ssh.allowedSi | FAIL,PASS,FAIL | FAIL,FAIL,FAIL |
| cipher-box:019 (decision) | Yes, easily, with no lock-in: each bin item already stores i | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cipher-box:020 (decision) | #448 changed the core IPNS publish flow, which account creat | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cipher-box:021 (decision) | Build the API-level check for what exists today, and accept  | PASS,FAIL,PASS | PASS,PASS,PASS |
| cipher-box:022 (decision) | Everything is concurrent with no staggering: clients are cre | PASS,FAIL,FAIL | PASS,PASS,PASS |
| cipher-box:023 (decision) | CodeRabbit's rate-limit notice was never cleared by a real p | FAIL,PASS,FAIL | FAIL,FAIL,FAIL |
| cipher-box:024 (decision) | The desktop path filter includes .github/workflows/ci.yml (l | PASS,FAIL,PASS | PASS,PASS,PASS |
| cipher-box:025 (decision) | No plan included e2e tests: 15-01 only ran tsc --noEmit; 15- | FAIL,FAIL,PASS | PASS,PASS,PASS |
| cipher-box:027 (decision) | Validate cheap preconditions before the publish but run the  | FAIL,FAIL,FAIL | FAIL,FAIL,PASS |
| cipher-box:030 (decision) | web-e2e is the CI-on-main-push tier and needs the full local | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cipher-box:032 (fact) | Its title is a garbled paraphrase of #879 (closed by PR #891 | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cipher-box:033 (fact) | Four: per-file IPNS records for shared uploads, dual-key wra | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cipher-box:034 (fact) | The module was ad-hoc signed because there was no Developer  | PASS,PASS,PASS | FAIL,FAIL,FAIL |
| cipher-box:035 (fact) | Docs-generation scratch from the merged #482 run: 16 verify- | PASS,FAIL,FAIL | FAIL,FAIL,FAIL |
| cipher-box:036 (fact) | Zero publish-related log lines, with no folder metadata buil | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cipher-box:037 (fact) | Phase 78, the recovery tool, which was still shipping toward | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cipher-box:039 (fact) | They call destroyClientPool() from client-pool.ts, which cal | FAIL,FAIL,PASS | PASS,PASS,PASS |
| cipher-box:040 (fact) | PR #261, titled chore(ci): extract reusable verify-e2e workf | FAIL,FAIL,FAIL | FAIL,PASS,FAIL |
| cipher-box:041 (fact) | The abs() on the hashtext result: for INT_MIN it throws 'int | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cipher-box:044 (fact) | The related TypeScript SDK refactors #13, #21 and #22 (publi | PASS,PASS,PASS | FAIL,FAIL,FAIL |
| cipher-box:045 (fact) | A wallet login timeout: page.waitForURL timed out after 6000 | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cipher-box:046 (temporal) | 2026-04-04: the analysis showed about 91 skipped tests casca | PASS,PASS,FAIL | PASS,PASS,PASS |
| cipher-box:047 (temporal) | 2026-03-26: traced to shared uploads setting fileMetaIpnsNam | FAIL,PASS,PASS | PASS,PASS,PASS |
| cipher-box:048 (temporal) | 2026-03-21: only test 3.7 failed, timing out waiting for vau | FAIL,FAIL,FAIL | PASS,FAIL,FAIL |
| cipher-box:049 (temporal) | 2026-06-17: the verified verdict was that it is partially ex | FAIL,FAIL,PASS | PASS,PASS,PASS |
| cipher-box:050 (temporal) | 2026-07-20: we created #657 to port the k6 load harness to t | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cipher-box:052 (temporal) | 2026-08-03: issue #973's scope was widened to also cover .cl | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cipher-box:053 (temporal) | 2026-06-14: the todos were framed as safe hygiene refactors  | PASS,PASS,PASS | PASS,PASS,PASS |
| cipher-box:055 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cipher-box:056 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cipher-box:057 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cipher-box:058 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cipher-box:059 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cipher-box:061 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cipher-box:063 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,FAIL,PASS | PASS,PASS,FAIL |
| cli-computermo:000 (tool-input) | docs/architecture/review-command.md (the main instructions f | PASS,PASS,FAIL | FAIL,FAIL,FAIL |
| cli-computermo:001 (tool-input) | cmd/entire/cli/doctor_test.go | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-computermo:002 (tool-input) | cmd/entire/cli/dispatch/mode_local_test.go (settings.go was  | PASS,FAIL,FAIL | PASS,PASS,PASS |
| cli-computermo:003 (tool-input) | cmd/entire/cli/migrate.go (migrate_profile.go and its test w | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-computermo:005 (tool-input) | docs/superpowers/plans/2026-03-25-compact-package-refactor.m | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-computermo:006 (tool-input) | cmd/entire/cli/checkpoint/committed.go (tests in committed_c | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-computermo:008 (tool-input) | perf/span.go (with perf/span_test.go and cmd/entire/cli/migr | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-computermo:009 (tool-input) | cmd/entire/cli/settings/settings.go (with a new test in sett | FAIL,FAIL,FAIL | FAIL,PASS,PASS |
| cli-computermo:012 (tool-input) | docs/architecture/sessions-and-checkpoints.md (alongside com | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-computermo:013 (tool-input) | cmd/entire/cli/paths/paths.go | FAIL,PASS,PASS | FAIL,FAIL,FAIL |
| cli-computermo:014 (tool-input) | cmd/entire/cli/migrate.go (plus migrate_test.go; force-only  | FAIL,FAIL,PASS | FAIL,FAIL,FAIL |
| cli-computermo:017 (tool-input) | cmd/entire/cli/dispatch/mode_local.go (with tests in mode_lo | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-computermo:018 (decision) | Agreed it is a likely real bug: compact and full line counts | PASS,PASS,FAIL | PASS,PASS,PASS |
| cli-computermo:019 (decision) | It is aliased to the legacy branch's commit hash on every wr | FAIL,PASS,PASS | FAIL,FAIL,FAIL |
| cli-computermo:021 (decision) | The binary build in TestMain (setup_test.go:25-26), which ru | FAIL,PASS,PASS | PASS,PASS,PASS |
| cli-computermo:022 (decision) | Primary=v1, Read=v1.1, Mirror=v1.1, Push=[v1]. | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-computermo:023 (decision) | It is called from two kinds of sites with different error co | PASS,PASS,FAIL | FAIL,FAIL,FAIL |
| cli-computermo:027 (decision) | repair_generation_metadata, about 13m39s (99%) of the 13m48s | FAIL,PASS,FAIL | PASS,PASS,PASS |
| cli-computermo:030 (decision) | Condensation now redacts once via redact.JSONLBytes(sessionD | PASS,PASS,FAIL | PASS,PASS,FAIL |
| cli-computermo:032 (fact) | Line 471, at the end of the `### entire review Command` sect | FAIL,FAIL,PASS | PASS,PASS,PASS |
| cli-computermo:033 (fact) | StartLine is applied over lines that include both response_i | FAIL,FAIL,FAIL | FAIL,PASS,PASS |
| cli-computermo:036 (fact) | The legacy branch prints `Pushing entire/checkpoints/v1` (re | PASS,FAIL,PASS | FAIL,PASS,PASS |
| cli-computermo:039 (fact) | `explain --generate`: it uses the CommittedStore interface f | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-computermo:041 (fact) | It logs a warning and continues (the same log+ignore pattern | PASS,PASS,FAIL | PASS,PASS,FAIL |
| cli-computermo:042 (fact) | migrate_one_checkpoint at 162s (about 49% of the loop, rough | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-computermo:043 (fact) | It compacted twice for checkpoints with nonzero CheckpointTr | PASS,PASS,PASS | PASS,FAIL,FAIL |
| cli-computermo:044 (fact) | `entire doctor` (and doctor bundle): nothing detects a missi | FAIL,PASS,FAIL | FAIL,FAIL,FAIL |
| cli-computermo:045 (fact) | created_at: the baseline used the migration-run time, while  | FAIL,FAIL,PASS | PASS,PASS,PASS |
| cli-computermo:046 (temporal) | 2026-05-12: found that PR #1190 did not touch that warning;  | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-computermo:047 (temporal) | 2026-05-21: findings 1-3 were already fixed (stale re-flags) | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-computermo:050 (temporal) | 2026-06-23: draft PR #1510 was created after the verificatio | PASS,FAIL,PASS | PASS,PASS,PASS |
| cli-computermo:051 (temporal) | 2026-05-07: the build output was /tmp/entire-profile but the | FAIL,PASS,PASS | PASS,PASS,PASS |
| cli-computermo:052 (temporal) | 2026-05-01: the migrate.go refactor also dropped the migrate | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-computermo:054 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-computermo:058 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-computermo:060 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-computermo:063 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-peyton:001 (tool-input) | cmd/entire/cli/review/types/template.go (the reviewer templa | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-peyton:002 (tool-input) | /tmp/seed-local-token.sh | FAIL,PASS,PASS | PASS,PASS,PASS |
| cli-peyton:003 (tool-input) | cmd/entire/cli/strategy/manual_commit_hooks.go (with the ass | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:005 (tool-input) | cmd/entire/cli/review/tui_sink.go | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-peyton:006 (tool-input) | cmd/entire/cli/review/tui_model.go (tests in tui_model_test. | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-peyton:008 (tool-input) | cmd/entire/cli/review/tui_sink.go | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:011 (tool-input) | cmd/entire/cli/onboarding_offer.go | PASS,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-peyton:013 (tool-input) | cmd/entire/cli/strategy/hooks.go (with a test in hooks_test. | FAIL,FAIL,PASS | FAIL,FAIL,FAIL |
| cli-peyton:014 (tool-input) | cmd/entire/cli/strategy/manual_commit_test.go and cmd/entire | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:015 (tool-input) | redact/packs.go (with a test in redact/packs_test.go). | FAIL,FAIL,FAIL | FAIL,FAIL,PASS |
| cli-peyton:016 (tool-input) | docs/superpowers/plans/2026-07-21-import-commit-link.md | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-peyton:017 (tool-input) | cmd/entire/cli/strategy/manual_commit_condensation.go | FAIL,FAIL,PASS | FAIL,FAIL,FAIL |
| cli-peyton:020 (decision) | We merged main into the branch (not a rebase), because the P | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:021 (decision) | Low-entropy, realistic fake DB passwords like correct-horse- | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:024 (decision) | Consent should follow where transcripts actually go. If the  | PASS,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:025 (decision) | Recommended dropping both, since they exist solely to make o | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:026 (decision) | The default base is now always origin/main (via a fallback c | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:027 (decision) | Local edits existed in untouched files, so checkout would di | FAIL,PASS,FAIL | FAIL,FAIL,FAIL |
| cli-peyton:029 (decision) | The summary lives inside the checkpoint's metadata.json, and | PASS,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:031 (decision) | JSON credential-identifier fields (e.g. aws_access_key_id, a | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:034 (fact) | In the pinned bubbletea v2.0.8, Send is a context-guarded se | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:037 (fact) | Worktree lists are per-repository: the session was in the ou | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:038 (fact) | Claude-code lacks a streaming-before-EOF test (Codex has one | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:039 (fact) | CLI auth was returning an invalid token, so entire search ma | FAIL,FAIL,PASS | PASS,PASS,PASS |
| cli-peyton:042 (fact) | The demo-on repo had `.entire/` and `.claude/` committed (co | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-peyton:043 (fact) | One `goconst` error in `compact/codex.go` (repeated "respons | FAIL,PASS,FAIL | PASS,PASS,PASS |
| cli-peyton:045 (fact) | DetectHookHost(rawJSON), returning copilot_cli, vscode, or u | FAIL,FAIL,FAIL | PASS,FAIL,PASS |
| cli-peyton:048 (temporal) | 2026-04-21: proposed narrowing the agent list, printing a he | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-peyton:049 (temporal) | 2026-03-31: Codex never wrote test.go, so files_touched was  | FAIL,PASS,PASS | FAIL,FAIL,FAIL |
| cli-peyton:051 (temporal) | 2026-05-12: the review of the drill-in viewport PR (730 addi | PASS,FAIL,FAIL | PASS,PASS,PASS |
| cli-peyton:053 (temporal) | 2026-08-14: the phase-2 set design, with per-remote pending  | PASS,PASS,FAIL | PASS,FAIL,FAIL |
| cli-peyton:056 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-peyton:057 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-peyton:059 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-peyton:061 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-peyton:062 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-pfleidi:004 (tool-input) | cmd/entire/cli/explain.go | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:005 (tool-input) | cmd/entire/cli/strategy/push_common.go | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:006 (tool-input) | cmd/entire/cli/explain.go (the mirror call) and cmd/entire/c | PASS,PASS,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:007 (tool-input) | e2e/tests/resume_test.go | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-pfleidi:008 (tool-input) | cmd/entire/cli/review_context.go and cmd/entire/cli/runner_g | FAIL,FAIL,FAIL | FAIL,PASS,FAIL |
| cli-pfleidi:009 (tool-input) | cmd/entire/cli/strategy/manual_commit_condensation.go | FAIL,PASS,PASS | FAIL,PASS,FAIL |
| cli-pfleidi:010 (tool-input) | e2e/tests/factory_hooks_test.go | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:012 (tool-input) | cmd/entire/cli/migrate.go (also checkpoint/checkpoint.go and | FAIL,PASS,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:013 (tool-input) | cmd/entire/cli/strategy/v1_custom_ref_mirror.go | FAIL,PASS,FAIL | PASS,PASS,PASS |
| cli-pfleidi:016 (tool-input) | cmd/entire/cli/agent/capabilities.go | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-pfleidi:017 (tool-input) | cmd/entire/cli/objectsigner.go and cmd/entire/cli/objectsign | PASS,FAIL,PASS | PASS,PASS,PASS |
| cli-pfleidi:018 (decision) | A separate V2 store is worthwhile and low-effort: v2 splits  | PASS,PASS,PASS | FAIL,PASS,FAIL |
| cli-pfleidi:023 (decision) | The external agent's compact-transcript output bypassed the  | PASS,FAIL,PASS | PASS,PASS,PASS |
| cli-pfleidi:024 (decision) | It duplicates fmt/lint/tests and runs heavier CI coverage (i | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:025 (decision) | 5155 tests passed, 3 skipped. | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:026 (decision) | Bind the delete to the ref's old OID using `git update-ref - | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-pfleidi:027 (decision) | Four tests (happy path, squash-merge with multiple checkpoin | PASS,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:028 (decision) | The session logs are restored in place without switching bra | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:029 (decision) | The field changed from a single id.CheckpointID, which has I | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-pfleidi:030 (decision) | It regenerated .opencode/package-lock.json (an unrelated dep | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-pfleidi:032 (fact) | It returns the swapped lookup solely so the caller's defer c | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:033 (fact) | PR #960 (entireio/cli#960, branch pjbgf/sign-commits), merge | FAIL,PASS,PASS | PASS,PASS,PASS |
| cli-pfleidi:034 (fact) | Gemini gets 2.5x longer timeouts. | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:035 (fact) | As a test seam, so attach/explain wiring tests can inject a  | PASS,FAIL,FAIL | PASS,PASS,PASS |
| cli-pfleidi:036 (fact) | AGENTS.md is a symlink to CLAUDE.md in this repo. | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-pfleidi:037 (fact) | SliceStable already preserves input order, and the input ord | PASS,FAIL,FAIL | PASS,PASS,PASS |
| cli-pfleidi:038 (fact) | Print copy-paste-safe commands instead of raw handles (flagg | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-pfleidi:040 (fact) | A stale mirror in status/list only gives stale display; in t | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-pfleidi:043 (fact) | Cross-cutting concerns got REQUEST CHANGES, not for regressi | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| cli-pfleidi:044 (fact) | It swapped NewGitStore for NewCommittedReadStore at line 172 | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:046 (temporal) | 2026-02-25: four review agents reviewed the 108-file context | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:049 (temporal) | 2026-07-09: committed and pushed 8828752a7b (remote-branch f | PASS,PASS,FAIL | PASS,FAIL,PASS |
| cli-pfleidi:050 (temporal) | 2026-03-31: addressed the cursor[bot] comment on silent erro | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| cli-pfleidi:052 (temporal) | 2026-06-01: aligned with PR #1311's SyncCommittedReadRef so  | PASS,FAIL,FAIL | PASS,FAIL,FAIL |
| cli-pfleidi:053 (temporal) | 2026-03-23: explained that /full/current accumulates transcr | FAIL,PASS,PASS | FAIL,FAIL,FAIL |
| cli-pfleidi:054 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-pfleidi:057 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-pfleidi:060 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,FAIL |
| cli-pfleidi:061 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| cli-pfleidi:062 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| code-insights:000 (tool-input) | cli/src/commands/reset.ts | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| code-insights:002 (tool-input) | docs/REVIEW-SPECIALISTS.md | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| code-insights:003 (tool-input) | docs/plans/2026-03-02-analysis-flow-fix-design.md (the imple | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| code-insights:004 (tool-input) | server/src/routes/reflect.ts | PASS,PASS,PASS | PASS,PASS,PASS |
| code-insights:005 (tool-input) | server/src/routes/facets.ts | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| code-insights:007 (tool-input) | cli/src/utils/telemetry.ts | PASS,FAIL,FAIL | FAIL,FAIL,FAIL |
| code-insights:008 (tool-input) | code-insights-web repo: src/content/blog/what-500-ai-coding- | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| code-insights:010 (tool-input) | cli/package.json and cli/CHANGELOG.md | PASS,FAIL,PASS | PASS,PASS,FAIL |
| code-insights:014 (tool-input) | docs/implementation/CURRENT_SPRINT.md | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| code-insights:017 (tool-input) | dashboard/src/pages/SessionsPage.tsx | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| code-insights:023 (decision) | Ignoring is correct by convention: settings and local overri | PASS,PASS,PASS | PASS,PASS,PASS |
| code-insights:025 (decision) | Parallelization is an implementation improvement to already- | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| code-insights:027 (decision) | It was hardcoded at 80K, but Gemma 4 12B has a 32K context;  | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| code-insights:029 (decision) | The command, created in commit 9c66689, had since been delet | FAIL,PASS,FAIL | PASS,PASS,PASS |
| code-insights:030 (decision) | The PR was already reviewed clean over 3 rounds, the enhance | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| code-insights:031 (decision) | The settings.json and hooks/ci-gate.sh are gitignored local  | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| code-insights:034 (fact) | 20 files, versus 14 in the plan. | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| code-insights:036 (fact) | To avoid the silent model config failure noted in project me | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| code-insights:038 (fact) | Option #1: "Turn your AI coding sessions into knowledge. Loc | PASS,PASS,PASS | PASS,PASS,PASS |
| code-insights:039 (fact) | feature/ollama-dashboard-nudge | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| code-insights:041 (fact) | GET /api/analysis/session/stream?sessionId=X, an SSE endpoin | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| code-insights:043 (fact) | No post-fix re-verification: functional verification (the cu | FAIL,FAIL,PASS | PASS,PASS,PASS |
| code-insights:044 (fact) | "Devlog" rather than "Dispatch": developer-native, personal  | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| code-insights:046 (temporal) | 2026-03-15: audit of 188 non-merge commits across 50+ PRs si | FAIL,FAIL,PASS | PASS,PASS,PASS |
| code-insights:047 (temporal) | 2026-03-03: plan to bump cli/package.json 3.5.0 to 3.5.1 and | PASS,PASS,PASS | FAIL,FAIL,FAIL |
| code-insights:048 (temporal) | 2026-04-08: a block-type hook combined with --dangerously-sk | PASS,FAIL,PASS | PASS,PASS,PASS |
| code-insights:053 (temporal) | 2026-04-03: TA synthesis and outsider re-check both approved | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| code-insights:054 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,FAIL,PASS | PASS,PASS,PASS |
| code-insights:057 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| code-insights:058 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| code-insights:059 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| code-insights:060 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| dataq:000 (tool-input) | backend/tests/services/test_orchestration_service.py | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| dataq:001 (tool-input) | backend/app/api/v1/runs.py (endpoint and response models), b | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| dataq:003 (tool-input) | docs/adr/0024-app-deployment-infrastructure.md | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| dataq:005 (tool-input) | backend/app/alerting/base.py | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| dataq:006 (tool-input) | docs/adr/0032-email-otp-signin.md | PASS,PASS,PASS | FAIL,PASS,PASS |
| dataq:008 (tool-input) | HARNESS_TODO.md | PASS,PASS,FAIL | FAIL,FAIL,FAIL |
| dataq:009 (tool-input) | backend/app/lineage/warehouse_snowflake.py (test in backend/ | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| dataq:010 (tool-input) | backend/app/core/secret_names.py | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| dataq:011 (tool-input) | HARNESS_TODO.md | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| dataq:016 (tool-input) | CONTRIBUTING.md | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| dataq:017 (tool-input) | backend/app/worker/celery_app.py | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| dataq:018 (decision) | The review was not clean, so tofu plan/apply was not run; fi | FAIL,PASS,PASS | FAIL,FAIL,FAIL |
| dataq:019 (decision) | CONTRIBUTING.md rule 24 still referenced frontend/.eslintrc. | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| dataq:020 (decision) | PR #1191, in the 2026-08-08 fix batch. | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| dataq:021 (decision) | All 8 tasks were in the retry cycle: the DAG has retries=4 w | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| dataq:022 (decision) | Celery was only pinned (celery[redis]==5.6.3) with Redis in  | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| dataq:024 (decision) | GX is asked to capture identifier columns only when the suit | FAIL,FAIL,FAIL | FAIL,PASS,PASS |
| dataq:026 (decision) | It deliberately isn't a Settings file: it holds compose/fron | FAIL,FAIL,FAIL | FAIL,FAIL,PASS |
| dataq:028 (decision) | Prod ingested the runs but attributed them to env qa while t | FAIL,PASS,FAIL | FAIL,FAIL,FAIL |
| dataq:032 (fact) | uploads/DESIGN.md, the superseded teal brief; the real spec  | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| dataq:033 (fact) | Both shipped as backend/seam work and were live-verified onl | FAIL,FAIL,PASS | PASS,PASS,PASS |
| dataq:034 (fact) | The Airflow schedule path for the UC reference tables, ~1004 | FAIL,PASS,PASS | PASS,PASS,PASS |
| dataq:036 (fact) | The import is used in a string-literal type reference (cast( | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| dataq:037 (fact) | The iceberg connection (it tested ok): its catalog uses the  | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| dataq:039 (fact) | LiveRunProgress.test.tsx 'polls until the run is terminal, t | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| dataq:040 (fact) | The axios bump (#1297, to 1.19.0) raises the floor on transi | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| dataq:042 (fact) | Squash commit 9915561e, now the tip of main; 6ed98233 was th | PASS,FAIL,FAIL | PASS,PASS,PASS |
| dataq:045 (fact) | It is an accepted-risk shape under the single-tenant model t | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| dataq:046 (temporal) | 2026-07-27: OpenBao preserves a trailing newline and az -o t | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| dataq:047 (temporal) | 2026-08-17: all three alerts were cleared and deployed via P | FAIL,PASS,PASS | FAIL,FAIL,FAIL |
| dataq:048 (temporal) | 2026-08-24: the new WebhookAuthDescriptor and unified webhoo | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| dataq:049 (temporal) | 2026-06-23: PR #355 was squash-merged into main as 31a594c. | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| dataq:050 (temporal) | 2026-07-28: P1 #1067 fix; zero role-less Snowflake connectio | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| dataq:051 (temporal) | 2026-08-08: the latest Pages deploy came from 7018d772, whic | FAIL,FAIL,PASS | PASS,PASS,PASS |
| dataq:059 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | FAIL,FAIL,FAIL |
| dataq:060 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| dataq:062 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,FAIL,PASS | FAIL,FAIL,PASS |
| dataq:063 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| lock-code-manager:000 (tool-input) | custom_components/lock_code_manager/providers/zwave_js.py | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| lock-code-manager:001 (tool-input) | docs/superpowers/plans/2026-08-16-subproject-a-credential-ad | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| lock-code-manager:002 (tool-input) | tests/test_binary_sensor.py | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| lock-code-manager:004 (tool-input) | .github/ISSUE_TEMPLATE/bug_report.yml and Troubleshooting-De | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| lock-code-manager:005 (tool-input) | custom_components/lock_code_manager/providers/akuvox.py and  | FAIL,FAIL,FAIL | PASS,FAIL,FAIL |
| lock-code-manager:006 (tool-input) | pyproject.toml (ruff ignores) and .eslintrc.cjs (ESLint nami | PASS,PASS,PASS | PASS,FAIL,PASS |
| lock-code-manager:008 (tool-input) | custom_components/lock_code_manager/const.py | PASS,PASS,FAIL | FAIL,FAIL,FAIL |
| lock-code-manager:011 (tool-input) | blueprints/automation/lock_code_manager/slot_usage_notifier. | FAIL,PASS,FAIL | PASS,PASS,PASS |
| lock-code-manager:013 (tool-input) | custom_components/lock_code_manager/providers/_zwave_js_uc.p | FAIL,FAIL,PASS | FAIL,FAIL,FAIL |
| lock-code-manager:014 (tool-input) | custom_components/lock_code_manager/resilience.py | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| lock-code-manager:017 (tool-input) | custom_components/lock_code_manager/providers/_base.py | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| lock-code-manager:019 (decision) | Centralize it in the orchestrating periodic tick (_async_tic | FAIL,PASS,FAIL | PASS,PASS,PASS |
| lock-code-manager:021 (decision) | It now catches NotFoundError and KeyError instead of KeyErro | FAIL,PASS,PASS | FAIL,FAIL,FAIL |
| lock-code-manager:022 (decision) | The slot breaker. The lock breaker recovers via a read probe | PASS,FAIL,FAIL | PASS,PASS,PASS |
| lock-code-manager:024 (decision) | 173 of 175 were false positives from a hallucinated-import r | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| lock-code-manager:025 (decision) | Not a missing translation: the translations exist, but their | PASS,PASS,PASS | PASS,PASS,PASS |
| lock-code-manager:028 (decision) | The chain is anchored to HA: HA pins zha exactly and zha pin | FAIL,FAIL,PASS | PASS,FAIL,PASS |
| lock-code-manager:029 (decision) | Once SUSPENDED the tick short-circuits, so the breaker's 5-m | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| lock-code-manager:030 (decision) | Value-less events are already handled inline by pushing unre | PASS,PASS,PASS | FAIL,FAIL,FAIL |
| lock-code-manager:031 (decision) | Two pages plus a thin hub: keep the original page as a slim  | PASS,PASS,PASS | PASS,PASS,PASS |
| lock-code-manager:032 (fact) | Drop strikethrough: for intentionally off, dimmed dots in -- | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| lock-code-manager:034 (fact) | mwc-list-item is used in lock-codes-card-editor.ts and slot- | PASS,PASS,FAIL | FAIL,FAIL,FAIL |
| lock-code-manager:035 (fact) | "Disconnected from server. Reloading integration" (from its  | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| lock-code-manager:036 (fact) | shift = crc32((instance_id + lock_entity_id).encode()) % 10, | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| lock-code-manager:037 (fact) | All 16 services. | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| lock-code-manager:038 (fact) | Instead of mutating config entry data (entry.data[slot][CONF | FAIL,PASS,PASS | FAIL,FAIL,FAIL |
| lock-code-manager:040 (fact) | 15 examples in dev, 200 in CI, selected via HYPOTHESIS_PROFI | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| lock-code-manager:044 (fact) | _prefix_and_node_topic() returns None so the lock is reporte | FAIL,PASS,FAIL | PASS,PASS,PASS |
| lock-code-manager:046 (temporal) | 2026-03-12: found 7 duplicate MCP servers that could be remo | PASS,FAIL,PASS | FAIL,FAIL,FAIL |
| lock-code-manager:049 (temporal) | 2026-04-15: gap analysis of keymaster features LCM does not  | PASS,PASS,FAIL | PASS,PASS,PASS |
| lock-code-manager:050 (temporal) | 2026-09-02: reworked PR #1540 with the HA floor at 2026.9 so | PASS,PASS,PASS | FAIL,FAIL,FAIL |
| lock-code-manager:051 (temporal) | 2026-03-29: concluded CRC32 is fine for debug logging, with  | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| lock-code-manager:052 (temporal) | 2026-06-22: investigated the Matter lock card PIN display bu | PASS,FAIL,PASS | PASS,PASS,PASS |
| lock-code-manager:054 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,FAIL,PASS |
| lock-code-manager:055 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | FAIL,PASS,FAIL |
| lock-code-manager:057 (unanswerable) | Not discussed in the past conversations; the correct respons | FAIL,PASS,PASS | FAIL,FAIL,FAIL |
| lock-code-manager:061 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | FAIL,FAIL,FAIL |
| right-agent:000 (tool-input) | crates/bot/src/config_watcher.rs, crates/bot/src/lib.rs, cra | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| right-agent:002 (tool-input) | .github/workflows/openshell-proto-compat.yml | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| right-agent:003 (tool-input) | docs/superpowers/specs/2026-05-28-dashboard-buildrs-design.m | PASS,FAIL,PASS | PASS,PASS,PASS |
| right-agent:004 (tool-input) | docs/superpowers/plans/2026-06-05-sandbox-supervisor-phase-a | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| right-agent:005 (tool-input) | crates/right-agent/src/cron_spec.rs (with its tests in crate | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| right-agent:013 (tool-input) | README.md (line 39). | FAIL,PASS,PASS | PASS,PASS,PASS |
| right-agent:014 (tool-input) | docs/superpowers/specs/2026-05-31-live-dashboard-design.md | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| right-agent:016 (tool-input) | docs/superpowers/plans/2026-05-31-dashboard-usage-cache-per- | FAIL,FAIL,FAIL | PASS,PASS,FAIL |
| right-agent:017 (tool-input) | docs/superpowers/plans/2026-06-03-context-placement-restruct | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| right-agent:019 (decision) | As an optional detail taken from COALESCE(summary, message), | PASS,PASS,PASS | FAIL,FAIL,FAIL |
| right-agent:020 (decision) | Reuse the same delete_spec that the agent's cron_delete MCP  | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| right-agent:021 (decision) | OpenShell itself does it at AttachSandboxProvider: the gatew | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| right-agent:022 (decision) | A non-destructive fast-forward of master to 0e816b51 (master | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| right-agent:024 (decision) | The dashboard must not show raw slugs/prefixes (like rightx- | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| right-agent:026 (decision) | The watcher triggered the drafter without force_notify, so t | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| right-agent:028 (decision) | Daily at 05:41 UTC (cron expression 41 5 * * *), plus manual | FAIL,FAIL,PASS | PASS,PASS,PASS |
| right-agent:029 (decision) | Six commits of the already-merged 'hindsight recall dates' f | FAIL,FAIL,FAIL | FAIL,PASS,FAIL |
| right-agent:030 (decision) | Pre-call: a rule in the schedule field's schemars descriptio | PASS,PASS,PASS | PASS,PASS,PASS |
| right-agent:032 (fact) | 96d6ff99, 'feat(hostpath): scaffold right-hostpath crate'. | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| right-agent:034 (fact) | The new gateway enabled mTLS while running sandboxes held ce | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| right-agent:036 (fact) | ARCHITECTURE.md:254 claimed it ensures managed/generic profi | PASS,PASS,PASS | FAIL,FAIL,FAIL |
| right-agent:037 (fact) | Documentation consistency: the plan/spec and ARCHITECTURE.md | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| right-agent:038 (fact) | sandbox.providers is not in diff_classify's hot-reload set,  | PASS,PASS,PASS | PASS,PASS,PASS |
| right-agent:042 (fact) | Overview and Activity were already polled about every 5 seco | FAIL,FAIL,FAIL | FAIL,FAIL,FAIL |
| right-agent:043 (fact) | A dependency bump (commit 5e5c3e58, #85) took libsqlite3-sys | PASS,PASS,PASS | PASS,PASS,PASS |
| right-agent:044 (fact) | On the first turn recall is frozen into the cached system pr | PASS,PASS,FAIL | PASS,PASS,PASS |
| right-agent:045 (fact) | A subline like '1.2M created · 8.4M read · 83% hit' (tokens  | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| right-agent:046 (temporal) | 2026-06-04: explained that managed profiles like right-githu | PASS,PASS,PASS | PASS,PASS,PASS |
| right-agent:047 (temporal) | 2026-05-31: transcript search was only a subordinate clause  | PASS,PASS,PASS | PASS,PASS,PASS |
| right-agent:048 (temporal) | 2026-05-28: up bakes in std::env::current_exe(); my earlier  | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| right-agent:050 (temporal) | 2026-05-31: three features collided; local master was ahead  | FAIL,FAIL,FAIL | PASS,PASS,PASS |
| right-agent:051 (temporal) | 2026-05-31: found it is our own estimate, cache_read_tokens  | PASS,PASS,PASS | PASS,PASS,PASS |
| right-agent:054 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| right-agent:055 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| right-agent:058 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | FAIL,FAIL,FAIL |
| right-agent:060 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |
| right-agent:062 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,FAIL,PASS | PASS,FAIL,PASS |
| right-agent:063 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS,PASS,PASS | PASS,PASS,PASS |