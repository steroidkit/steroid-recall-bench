"""Report data for RESULTS.html: everything the page shows, computed from saved result files (no model calls).

  python -m harness.report_data --phase test --questions questions/final_test.jsonl

Writes results/<phase>/report_data.json with: per-arm accuracy and 95% CI (bootstrap over questions), the paired difference and decision
(from analysis.json), per-class and per-unit paired CIs, diagnostics (answered rate, accuracy when answered, and for Steroid the share of
answerable runs whose hits include the evidence session), operations (latency, cost, tokens), the Mem0 ingest for the units in scope,
the judge audit (audit.json) and the spend breakdown (harness.common).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np

from . import common, stats
from .common import ROOT

ABSTAIN = re.compile(r"nothing relevant found|information provided is not enough|not enough information|no relevant", re.I)
LABELS = {"decision": "Decisions", "fact": "Facts", "temporal": "Dates", "tool-input": "Files changed", "unanswerable": "Not discussed"}


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.open() if l.strip()] if p.exists() else []


def arm_ci(scores: dict[str, float], seed: int = 20261202, n_boot: int = 10000) -> tuple[float, float, float]:
    v = np.array(list(scores.values()))
    rng = np.random.default_rng(seed)
    m = v[rng.integers(0, len(v), (n_boot, len(v)))].mean(1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    return float(v.mean()), float(lo), float(hi)


def evidence_selected(row: dict, q: dict) -> bool:
    """Did Steroid's Step-1 hits include the session that holds the gold evidence?"""
    sid = q["evidence"]["session_id"][:8]
    return any(sid in (h.get("session_id") or "") for h in row.get("hits", []))


def build(phase: str, qpath: str) -> dict:
    out = ROOT / "results" / phase
    Q = {q["id"]: q for q in _jl(Path(qpath))}
    J = {r["key"]: r["verdict"] == "PASS" for r in _jl(out / "judge.jsonl")}
    A = json.loads((out / "analysis.json").read_text())
    rows = {a: [r for f in out.glob(f"{a}_*_r*.jsonl") if "ingest" not in f.name for r in _jl(f) if r["qid"] in Q] for a in ("steroid", "mem0")}
    passed = lambda a, r: (not r["failed"]) and J.get(f"{a}:{r['unit']}:{r['qid']}:r{r['run']}", False)
    sc = {a: stats.per_question([{"qid": r["qid"], "run": r["run"], "pass": passed(a, r)} for r in rs]) for a, rs in rows.items()}

    def sub(pred) -> dict:
        s = {a: {q: v for q, v in sc[a].items() if pred(Q[q])} for a in sc}
        b = stats.paired_bootstrap(s["steroid"], s["mem0"])
        return {"n": b["n"], "steroid": float(np.mean(list(s["steroid"].values()))), "mem0": float(np.mean(list(s["mem0"].values()))),
                "diff": b["diff"], "ci": [b["ci_lo"], b["ci_hi"]]}

    d: dict = {"n_questions": len(Q), "runs": len({r["run"] for r in rows["steroid"]}), "decision": A["decision"], "paired": A["paired"], "arms": {}}
    for a in ("steroid", "mem0"):
        m, lo, hi = arm_ci(sc[a])
        d["arms"][a] = {"acc": m, "ci": [lo, hi]}
    d["by_class"] = [dict(key=c, label=LABELS[c], **sub(lambda q, c=c: q["class"] == c)) for c in LABELS]
    d["by_unit"] = [dict(key=u, **sub(lambda q, u=u: q["unit"] == u)) for u in sorted({q["unit"] for q in Q.values()})]
    why = {}
    for a, rs in rows.items():
        ans = [r for r in rs if Q[r["qid"]]["class"] != "unanswerable"]
        tried = [r for r in ans if not ABSTAIN.search(r.get("answer") or "")]
        ok = sum(passed(a, r) for r in tried)
        w = {"answerable_runs": len(ans), "answered": len(tried) / len(ans), "correct_when_answered": ok / len(tried), "correct_overall": ok / len(ans)}
        if a == "steroid":
            w["evidence_selected"] = sum(evidence_selected(r, Q[r["qid"]]) for r in ans) / len(ans)
        why[a] = w
    d["why"] = why
    keys = ("secs_p50", "secs_p95", "answer_usd_per_q", "answer_input_tokens_per_q", "abstain_rate_on_answerable")
    d["ops"] = {a: {k: A["arms"][a][k] for k in keys} for a in ("steroid", "mem0")}
    units = {q["unit"] for q in Q.values()}
    ing = [r for u in units for r in _jl(ROOT / "results" / "mem0_store" / f"ingest_{u}.jsonl")]
    d["mem0_ingest"] = {"adds": len(ing), "failed": sum(not r["ok"] for r in ing), "memories": sum(r["memories"] for r in ing)}
    if (out / "audit.json").exists():
        d["audit"] = json.loads((out / "audit.json").read_text())
    t = common.total()
    p, o = t["proxy"], t["opencode"]
    early = t["phase0_manual"] + sum(p.get(k, 0) for k in ("mem0-toy", "mem0-patchcheck", "d0", "d1")) + \
        sum(v for k, v in o.items() if k.startswith(("d0/", "d1/", "c3")))
    d["spend"] = {"total": t["total_usd"], "cap": common.CFG["budget_usd"]["hard_cap"], "parts": [
        ["Feasibility and rehearsals", round(early, 2)],
        ["Question preparation", round(p.get("qgen", 0) + p.get("verify", 0), 2)],
        ["Dev run (incl. one-time Mem0 ingest)", round(p.get("dev", 0) + sum(v for k, v in o.items() if k.startswith("dev/")), 2)],
        ["Test run", round(p.get("test", 0) + sum(v for k, v in o.items() if k.startswith("test/")), 2)]]}
    return d


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True)
    ap.add_argument("--questions", required=True)
    a = ap.parse_args()
    data = build(a.phase, a.questions)
    prev = ROOT / "results" / a.phase / "report_data.json"
    if prev.exists():   # keep static, hand-checked fields (ingest USD from the dev ledger, corpus and jury descriptions)
        old = json.loads(prev.read_text())
        for k in ("corpus", "verification"):
            if k in old:
                data[k] = old[k]
        if "usd" in old.get("mem0_ingest", {}):
            data["mem0_ingest"]["usd"] = old["mem0_ingest"]["usd"]
    prev.write_text(json.dumps(data, indent=1))
    print(json.dumps({k: data[k] for k in ("arms", "why")}, indent=1))
