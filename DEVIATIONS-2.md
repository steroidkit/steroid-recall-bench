# Deviations log, study 2
Changes after the PREREGISTRATION-2 commit (`1ed4fb7`), as allowed by its section 8 (harness integration only; nothing changed because of an accuracy number).

| Id | Date | What | Why | Effect on results |
|---|---|---|---|---|
| S2-D1 | 2026-12-07 | The 2-question smoke test cost $0.12/question (before prompt caching), > 30% over the $0.07 estimate; per the plan's stop rule the evaluator paused and the owner approved continuing the dry run | Pre-agreed spend rule | None. Dry run measured $0.073/question |
| S2-D2 | 2026-12-07 | Judging moved out of the per-batch pipeline: `pipeline run --no-judge` writes answers only; `harness.s2_judge` judges the three answer sets in one interleaved batch; `harness.s2_analyze` applies §6 | Implements §6 ("judged in the same batch") | None on answers; makes the registered judging possible |
| S2-D3 | 2026-12-07 | `pipeline run` no longer requires the logging proxy when it neither judges nor runs Mem0 | Steroid's calls go through OpenCode, not the proxy | None |
