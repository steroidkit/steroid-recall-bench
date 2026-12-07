"""Report data for the study-2 results page (results/0.4.4/RESULTS.html): everything the page shows, computed from saved result files (no model calls).

  python -m harness.s2_report_data --questions questions/final_test.jsonl

Arms: s044 = Steroid 0.4.4 (results/s2test), mem0 = Mem0 OSS and s042 = Steroid 0.4.2 (study-1 answers, re-judged in the same batch).
Writes results/0.4.4/report_data.json: per-arm accuracy + 95% CI, H1/H2 (from results/s2test/analysis.json), per-class and per-unit values with paired CIs
(0.4.4 − Mem0 and 0.4.4 − 0.4.2), diagnostics (answered rate, accuracy when answered, evidence session selected), unanswerable accuracy, operations,
Step-0 diagnostics, the judge audit and the study-2 spend. Corpus and jury descriptions are carried over from study 1's report data.
"""
from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

import numpy as np

from . import common, stats
from .common import DATA, ROOT
from .report_data import ABSTAIN, LABELS, arm_ci, evidence_selected
from .s2_judge import OUT as SAME_BATCH, answer_rows

SEED = 20261207
ARMS = ("s044", "mem0", "s042")
OUTDIR = ROOT / "results" / "0.4.4"


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.open() if l.strip()] if p.exists() else []


def build(qpath: str) -> dict:
    Q = {q["id"]: q for q in _jl(Path(qpath))}
    J = {r["key"]: r["verdict"] == "PASS" for r in _jl(SAME_BATCH)}
    A = json.loads((ROOT / "results" / "s2test" / "analysis.json").read_text())
    rows = answer_rows(set(Q))
    passed = lambda a, r: (not r["failed"]) and J.get(f"{a}:{r['unit']}:{r['qid']}:r{r['run']}", False)
    sc = {a: stats.per_question([{"qid": r["qid"], "run": r["run"], "pass": passed(a, r)} for r in rs]) for a, rs in rows.items()}

    def sub(pred) -> dict:
        s = {a: {q: v for q, v in sc[a].items() if pred(Q[q])} for a in ARMS}
        vs_m = stats.paired_bootstrap(s["s044"], s["mem0"], seed=SEED)
        vs_o = stats.paired_bootstrap(s["s044"], s["s042"], seed=SEED)
        return {"n": vs_m["n"], **{a: float(np.mean(list(s[a].values()))) for a in ARMS},
                "diff": vs_m["diff"], "ci": [vs_m["ci_lo"], vs_m["ci_hi"]], "diff_042": vs_o["diff"], "ci_042": [vs_o["ci_lo"], vs_o["ci_hi"]]}

    d: dict = {"n_questions": len(Q), "runs": 3, "decision": A["H1"]["verdict"], "paired": A["H1"], "paired_042": A["H2"],
               "sensitivity": A["H1_sensitivity_study1_mem0_judgements"], "unanswerable": A["unanswerable_accuracy"], "floor": 0.90, "arms": {}}
    for a in ARMS:
        m, lo, hi = arm_ci(sc[a], seed=SEED)
        d["arms"][a] = {"acc": m, "ci": [lo, hi]}
    d["by_class"] = [dict(key=c, label=LABELS[c], **sub(lambda q, c=c: q["class"] == c)) for c in LABELS]
    d["by_unit"] = [dict(key=u, **sub(lambda q, u=u: q["unit"] == u)) for u in sorted({q["unit"] for q in Q.values()})]
    why = {}
    for a in ARMS:
        ans = [r for r in rows[a] if Q[r["qid"]]["class"] != "unanswerable"]
        tried = [r for r in ans if not ABSTAIN.search(r.get("answer") or "")]
        ok = sum(passed(a, r) for r in tried)
        w = {"answerable_runs": len(ans), "answered": len(tried) / len(ans), "correct_when_answered": ok / len(tried), "correct_overall": ok / len(ans)}
        if a != "mem0":
            w["evidence_selected"] = sum(evidence_selected(r, Q[r["qid"]]) for r in ans) / len(ans)
        why[a] = w
    d["why"] = why
    s1 = json.loads((ROOT / "results" / "test" / "report_data.json").read_text())
    r44 = rows["s044"]
    ans44 = [r for r in r44 if Q[r["qid"]]["class"] != "unanswerable"]
    d["ops"] = {
        "s044": {"secs_p50": stats.percentile([r["secs"] for r in r44], 50), "secs_p95": stats.percentile([r["secs"] for r in r44], 95),
                 "answer_usd_per_q": statistics.fmean(r["usage"]["usd"] for r in r44),
                 "answer_input_tokens_per_q": statistics.fmean(r["usage"]["in"] for r in r44),
                 "abstain_rate_on_answerable": sum(bool(ABSTAIN.search(r.get("answer") or "")) for r in ans44) / len(ans44),
                 "failed": sum(r["failed"] for r in r44), "runs": len(r44)},
        "mem0": {**s1["ops"]["mem0"], "failed": 0, "runs": 900}, "s042": {**s1["ops"]["steroid"], "failed": 0, "runs": 900}}
    sel = [r.get("selection") or {} for r in r44]
    tm = [s["timings_ms"] for s in sel if s.get("timings_ms")]
    d["step0"] = {"runs": len(sel), "fallback_runs": sum(1 for s in sel if s.get("fallback")),
                  "runs_with_vectors": sum(1 for s in sel if s.get("dense_candidates", 0) > 0),
                  "reranked_20": sum(1 for s in sel if s.get("reranked") == 20),
                  "selection_ms_p50": stats.percentile([t["total"] for t in tm], 50), "selection_ms_p95": stats.percentile([t["total"] for t in tm], 95),
                  "rerank_ms_p50": stats.percentile([t.get("rerank", 0) for t in tm], 50),
                  "nothing_found_without_model_call": sum(1 for r in r44 if r["usage"]["calls"] == 0)}
    rss = DATA / "s2-test-rss.tsv"
    if rss.exists():
        peaks: dict[str, int] = {}
        for line in rss.read_text().splitlines():
            _, pid, kb = line.split("\t")
            peaks[pid] = max(peaks.get(pid, 0), int(kb))
        v = sorted(peaks.values())
        d["step0"]["peak_rss_mb_max"] = round(v[-1] / 1024)
        d["step0"]["peak_rss_mb_median"] = round(v[len(v) // 2] / 1024)
    d["audit"] = json.loads((ROOT / "results" / "s2test" / "audit.json").read_text())
    d["audit"].pop("disagreements", None)
    d["audit_study1"] = {k: v for k, v in s1["audit"].items() if k != "disagreements"}
    led = {k: v for k, v in common.proxy_spend().items() if k.startswith("s2")}
    usd = lambda ph: sum(r["usage"]["usd"] for f in (ROOT / "results" / ph).glob("steroid_*_r*.jsonl") for r in _jl(f))
    dry = usd("s2smoke") + usd("s2dev") + usd("s2neg") + sum(v for k, v in led.items() if k in ("s2smoke", "s2dev", "s2neg"))
    test_answers = usd("s2test")
    judging = led.get("s2judge", 0.0)
    total = common.study2_total()
    d["spend"] = {"total": total, "cap": common.CFG["study2"]["hard_cap"], "parts": [
        ["Smoke test and dry run (incl. judging)", round(dry, 2)],
        ["Test run, Steroid 0.4.4 answers", round(test_answers, 2)],
        ["Judging all three answer sets", round(judging, 2)]],
        "unattributed": round(total - dry - test_answers - judging, 2), "all_studies_total": common.total()["total_usd"]}
    d["corpus"], d["verification"] = s1["corpus"], s1["verification"]
    d["builds"] = {"s044": {"version": "0.4.4", "sha256": common.CFG["study2"]["steroid_sha256"]}, "s042": {"version": "0.4.2", "sha256": common.CFG["pins"]["steroid_sha256"]}}
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", required=True)
    a = ap.parse_args()
    data = build(a.questions)
    OUTDIR.mkdir(parents=True, exist_ok=True)
    (OUTDIR / "report_data.json").write_text(json.dumps(data, indent=1))
    print(json.dumps({k: data[k] for k in ("decision", "arms", "unanswerable", "why", "spend")}, indent=1, default=float))
