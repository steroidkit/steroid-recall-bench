"""Study 2 pre-registered analysis (PREREGISTRATION-2 §6). No model calls. Writes results/s2test/analysis.json + analysis.md.

H1  Steroid 0.4.4 - Mem0 (same-batch judgements): WIN = CI > 0 AND diff >= 5 pts AND 0.4.4 unanswerable >= 90%;
    "WIN on accuracy, fails the unanswerable floor" when only the floor fails; LOSS = CI < 0; else TIE. Sensitivity: Mem0 on study 1's judgements.
H2  Steroid 0.4.4 - Steroid 0.4.2: improved / regressed / no clear change.
Per question = mean PASS over its runs (failed runs = wrong); bootstrap over questions, 10,000 resamples, seed 20261207.

  python -m harness.s2_analyze --questions questions/final_test.jsonl
"""
from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

from .common import ROOT
from .s2_judge import OUT as SAME_BATCH, PHASE, answer_rows
from .stats import accuracy, paired_bootstrap, per_question, percentile

SEED = 20261207
MARGIN = 0.05
FLOOR = 0.90


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.open() if l.strip()] if p.exists() else []


def scores(rows: list[dict], label: str, verdicts: dict[str, bool], key_label: str | None = None) -> dict[str, float]:
    vs = []
    for r in rows:
        k = f"{key_label or label}:{r['unit']}:{r['qid']}:r{r['run']}"
        vs.append({"qid": r["qid"], "run": r["run"], "pass": (not r["failed"]) and verdicts.get(k, False)})
    return per_question(vs)


def decide_h1(boot: dict, unanswerable_acc: float) -> str:
    if boot["ci_lo"] > 0 and boot["diff"] >= MARGIN:
        return "WIN" if unanswerable_acc >= FLOOR else "WIN on accuracy, fails the unanswerable floor"
    if boot["ci_hi"] < 0:
        return "LOSS"
    return "TIE"


def decide_h2(boot: dict) -> str:
    return "improved" if boot["ci_lo"] > 0 else "regressed" if boot["ci_hi"] < 0 else "no clear change"


def main(qpath: str) -> dict:
    qmap = {q["id"]: q for q in _jl(Path(qpath))}
    cls = {q: v["class"] for q, v in qmap.items()}
    rows = answer_rows(set(qmap))
    same = {r["key"]: r["verdict"] == "PASS" for r in _jl(SAME_BATCH)}
    s1 = {r["key"]: r["verdict"] == "PASS" for r in _jl(ROOT / "results" / "test" / "judge.jsonl")}
    sc = {lab: scores(rows[lab], lab, same) for lab in rows}
    mem0_s1 = scores(rows["mem0"], "mem0", s1)                       # study 1's original judgements (sensitivity)
    neg = [q for q in qmap if cls[q] == "unanswerable"]
    unans = {lab: statistics.fmean(sc[lab][q] for q in neg) for lab in sc}
    h1 = paired_bootstrap(sc["s044"], sc["mem0"], seed=SEED)
    h1s = paired_bootstrap(sc["s044"], mem0_s1, seed=SEED)
    h2 = paired_bootstrap(sc["s044"], sc["s042"], seed=SEED)
    res = {
        "n_questions": len(qmap), "n_unanswerable": len(neg),
        "accuracy": {lab: accuracy(sc[lab], cls) for lab in sc} | {"mem0_study1_judge": accuracy(mem0_s1, cls)},
        "unanswerable_accuracy": unans,
        "H1": {**h1, "verdict": decide_h1(h1, unans["s044"])},
        "H1_sensitivity_study1_mem0_judgements": {**h1s, "verdict": decide_h1(h1s, unans["s044"])},
        "H2": {**h2, "verdict": decide_h2(h2)},
        "judged_same_batch": sum(1 for k in same if k.split(":")[0] in rows),
    }
    # secondary (descriptive)
    by_unit = defaultdict(dict)
    for lab in sc:
        for u in sorted({qmap[q]["unit"] for q in qmap}):
            qs = [q for q in qmap if qmap[q]["unit"] == u]
            by_unit[u][lab] = statistics.fmean(sc[lab][q] for q in qs)
    res["by_unit"] = by_unit
    by_agent = defaultdict(dict)
    for lab in sc:
        for ag in sorted({(qmap[q].get("evidence") or {}).get("agent") or "none" for q in qmap}):
            qs = [q for q in qmap if ((qmap[q].get("evidence") or {}).get("agent") or "none") == ag]
            by_agent[ag][lab] = {"acc": statistics.fmean(sc[lab][q] for q in qs), "n": len(qs)}
    res["by_evidence_agent"] = by_agent
    r44 = rows["s044"]
    sel = [r.get("selection") or {} for r in r44]
    res["steroid_044_ops"] = {
        "runs": len(r44), "failed": sum(r["failed"] for r in r44), "usd_per_q": statistics.fmean(r["usage"]["usd"] for r in r44),
        "usd_total": sum(r["usage"]["usd"] for r in r44), "input_tokens_per_q": statistics.fmean(r["usage"]["in"] for r in r44),
        "secs_p50": percentile([r["secs"] for r in r44], 50), "secs_p95": percentile([r["secs"] for r in r44], 95),
        "fallback_runs": sum(1 for s in sel if s.get("fallback")), "runs_with_dense": sum(1 for s in sel if s.get("dense_candidates", 0) > 0),
        "selection_ms_p50": percentile([s["timings_ms"]["total"] for s in sel if s.get("timings_ms")], 50),
        "selection_ms_p95": percentile([s["timings_ms"]["total"] for s in sel if s.get("timings_ms")], 95),
    }
    out = ROOT / "results" / PHASE
    (out / "analysis.json").write_text(json.dumps(res, indent=1, default=float))
    pct = lambda x: f"{100 * x:.1f}%"
    L = ["# Study 2 analysis (pre-registered, PREREGISTRATION-2 §6)", "",
         f"Questions {len(qmap)} (unanswerable {len(neg)}), 3 runs per arm; same-batch judgements: {res['judged_same_batch']}.", "",
         "| | Steroid 0.4.4 | Mem0 | Steroid 0.4.2 |", "|---|---|---|---|",
         f"| accuracy (all 300) | {pct(res['accuracy']['s044']['overall'])} | {pct(res['accuracy']['mem0']['overall'])} | {pct(res['accuracy']['s042']['overall'])} |",
         f"| unanswerable (40) | {pct(unans['s044'])} | {pct(unans['mem0'])} | {pct(unans['s042'])} |", ""]
    for name, b in (("H1 0.4.4 - Mem0", res["H1"]), ("H1 sensitivity (Mem0 on study-1 judgements)", res["H1_sensitivity_study1_mem0_judgements"]),
                    ("H2 0.4.4 - 0.4.2", res["H2"])):
        L.append(f"- **{name}**: {100 * b['diff']:+.1f} pts, 95% CI [{100 * b['ci_lo']:+.1f}, {100 * b['ci_hi']:+.1f}] → **{b['verdict']}**")
    L += ["", "| class | 0.4.4 | Mem0 | 0.4.2 |", "|---|---|---|---|"]
    for c, v in res["accuracy"]["s044"]["by_class"].items():
        L.append(f"| {c} (n={v['n']}) | {pct(v['acc'])} | {pct(res['accuracy']['mem0']['by_class'][c]['acc'])} | {pct(res['accuracy']['s042']['by_class'][c]['acc'])} |")
    (out / "analysis.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", required=True)
    main(ap.parse_args().questions)
