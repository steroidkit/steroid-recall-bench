# Deviations log
Every change after the pre-registration commit (`03baac9`, 2026-12-03) is recorded here, with its reason (see PREREGISTRATION.md section 8).
All entries below are harness fixes made after the dev run and before the freeze. None changes either system, the questions or the scoring rules.

| # | Change | Reason | Effect on dev results |
|---|---|---|---|
| D1 | The two arms now run one after the other (Steroid two units at a time, then Mem0) instead of at the same time. | In the dev run all units of both arms called gpt-4o at once and hit the organisation's tokens-per-minute limit (Mem0's answer calls logged 429 errors). A real user's machine has no such contention. | Dev ran concurrently; two Steroid answers were affected (see D2). |
| D2 | A Steroid answer that is Steroid's own caller timeout ("timed out after 75s") with ZERO tokens consumed is treated as an infrastructure failure: retried once after a back-off and logged. A second such timeout still counts as incorrect. A timeout after tokens were used is product behaviour and counts as incorrect. | The pre-registration (section 5) retries infrastructure failures such as rate limits. Two dev answers timed out with zero tokens during the rate-limit peak; Mem0's own harness already retries rate-limited calls up to 5 times. | 2 of 60 dev Steroid answers (counted incorrect in the dev report). |
| D3 | Mem0 is ingested once into a single store shared by all phases (`results/mem0_store/`); later phases never re-ingest. | Without this the test phase would have ingested every session a second time into the same Mem0 users, duplicating memories. | None (dev performed the only ingest: 5,328 adds, 0 failed). |
