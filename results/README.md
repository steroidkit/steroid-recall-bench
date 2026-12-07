# Results by release

One folder per Steroid release evaluated, each with the same files:

| File | What it is |
|---|---|
| `RESULTS.html` | The results page (charts, tables, method, cost, limitations). Open it in a browser. |
| `RESULTS.md` | The written results (headline, decision, why, how it was run, limitations). |
| `report_data.json` | Every number the page shows, generated from the saved answers and verdicts (no model calls). |
| `analysis.json`, `analysis.md` | The pre-registered analysis: per-question scores, paired bootstrap, decision rule. |
| `audit.json` | The blind judge audit (20% sample, three-model cross-family panel). |

| Release | Study | Compared with | Decision | Pre-registration / freeze |
|---|---|---|---|---|
| [`0.4.2/`](0.4.2/) | Study 1 (2026-12-03) | Mem0 OSS | LOSS: 35.3% vs 56.1% | `PREREGISTRATION.md`, `FREEZE.md` |
| [`0.4.4/`](0.4.4/) | Study 2 (2026-12-07) | Mem0 OSS, and Steroid 0.4.2 on the same questions | WIN on accuracy, fails the unanswerable floor: 78.7% vs 55.2% (0.4.2: 35.7%) | `PREREGISTRATION-2.md`, `FREEZE-2.md` |

`0.4.4/` also has `index_check.json` (the pre-run check that 0.4.4 indexed the same sessions, turns and dates as study 1).
The 0.4.4 page shows 0.4.2 and Mem0 in the same colours as the 0.4.2 page, so each system keeps its colour across releases.

Raw per-phase files (answers, verdicts, logs) stay in the phase folders next to these (`test/`, `dev/` for study 1; `s2test/`, `s2dev/`, `s2neg/` for study 2).
Regenerate a page: `python -m harness.s2_report_data --questions questions/final_test.jsonl` then
`python -m tools.render_results --template report/template-0.4.4.html --data results/0.4.4/report_data.json --out results/0.4.4/RESULTS.html`
(study 1: `harness.report_data` + `report/template.html`).

Correction (2026-12-08, wording only): the speed-and-cost caption on both pages said Mem0's per-question cost included building its memory; it does not (that one-off cost is its own row). No number changed.
