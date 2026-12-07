# Report: phase `d1`

| arm | asked | failures | accuracy | p50 s | p95 s | answer-side $/q | input tokens/q | model calls/q | judge $/q |
|---|---|---|---|---|---|---|---|---|---|
| steroid | 30 | 0 | 0.37 (n=30) | 2 | 7 | $0.0395 | 10868 | 2.5 | $0.0056 |
| mem0 | 30 | 0 | 0.43 (n=30) | 4 | 8 | $0.0624 | 23149 | 2.0 | $0.0112 |

## Per class
| class | steroid | mem0 |
|---|---|---|
| decision | 0.20 (n=5) | 0.80 (n=5) |
| fact | 0.25 (n=8) | 0.38 (n=8) |
| temporal | 0.33 (n=3) | 0.33 (n=3) |
| tool-input | 0.22 (n=9) | 0.22 (n=9) |
| unanswerable | 1.00 (n=5) | 0.60 (n=5) |

Mem0 ingest this phase: 316 adds, 1329 memories, 0 failed, $0.7349 ($0.00233/add).

## Projection for the full test (300 questions x 3 runs, both arms) [est. from this phase's means]
- Steroid: $41  |  Mem0 questions: $66  |  Mem0 ingest (5328 adds): $12
- **Projected test total: $119**  (+ dev 60q ~$7, rehearsal, contingency)
- Spend to date (all phases): $9.64 of $300 hard cap

## Per question
| key | gold | steroid | mem0 |
|---|---|---|---|
| reh-agentmux:001 (tool-input) | src/client.zig, src/client_terminal.zig, src/main.zig and sr | FAIL | FAIL |
| reh-agentmux:003 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | PASS |
| reh-agentmux:004 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | PASS |
| reh-git-sync:000 (tool-input) | internal/gitproto/push.go (the default constant) and interna | FAIL | FAIL |
| reh-git-sync:001 (tool-input) | internal/planner/planner.go | FAIL | FAIL |
| reh-git-sync:002 (tool-input) | internal/syncer/ssh_docker_test.go | FAIL | PASS |
| reh-git-sync:003 (tool-input) | example_test.go at the repository root. | PASS | FAIL |
| reh-git-sync:004 (tool-input) | cmd/git-sync/bootstrap.go, cmd/git-sync/syncplan.go, interna | FAIL | FAIL |
| reh-git-sync:005 (tool-input) | internal/syncer/integration_test.go | FAIL | FAIL |
| reh-git-sync:006 (tool-input) | internal/gitproto/refs.go (tests in refs_test.go; the v2 con | PASS | PASS |
| reh-git-sync:007 (tool-input) | cmd/git-sync/flags.go and cmd/git-sync/convert_sha256.go, wi | FAIL | FAIL |
| reh-git-sync:010 (decision) | The ticket ENT-2054 was left In Progress, and the batched-cu | PASS | FAIL |
| reh-git-sync:011 (decision) | It escalates from TargetMaxPack (self-imposed, about 512 MiB | FAIL | PASS |
| reh-git-sync:013 (decision) | The guard runs after githubBatchLimit, so for GitHub sources | FAIL | PASS |
| reh-git-sync:014 (decision) | It precomputes checkpoints via newSession and PlanCheckpoint | FAIL | PASS |
| reh-git-sync:015 (decision) | To make the demo server more stable: the fake host alias poi | FAIL | PASS |
| reh-git-sync:016 (fact) | Not a git-sync bug: GitHub Push Protection (secret scanning) | PASS | PASS |
| reh-git-sync:017 (fact) | contexts.json, combined with cluster discovery, whereas git- | FAIL | PASS |
| reh-git-sync:018 (fact) | internal/syncer/syncer.go, alongside the protocol-v2 helper  | FAIL | FAIL |
| reh-git-sync:019 (fact) | "Invalid command:", "GIT_PROTOCOL='version=2'" and "git-uplo | FAIL | FAIL |
| reh-git-sync:020 (fact) | Protocol v2 uses delimiter packets and sectioned responses,  | FAIL | PASS |
| reh-git-sync:021 (fact) | It fetches a commit-only graph, builds the first-parent chai | PASS | FAIL |
| reh-git-sync:022 (fact) | relay_reason=bootstrap-resume-marker, followed by the mirror | FAIL | FAIL |
| reh-git-sync:023 (fact) | Four tweets: announcement, why it is different with a screen | FAIL | FAIL |
| reh-git-sync:024 (temporal) | 2026-04-11: reviewed the commit introducing pkg/gitsync and  | FAIL | PASS |
| reh-git-sync:025 (temporal) | 2026-06-18: concluded git has no native wildcard delete; rec | PASS | FAIL |
| reh-git-sync:026 (temporal) | 2026-04-14: concluded shallow/deepen could help more than av | FAIL | FAIL |
| reh-git-sync:028 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | PASS |
| reh-git-sync:030 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | FAIL |
| reh-git-sync:031 (unanswerable) | Not discussed in the past conversations; the correct respons | PASS | FAIL |