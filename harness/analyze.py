"""Pre-registered analysis (PREREGISTRATION.md section 6): per-question mean over runs, paired bootstrap on Steroid - Mem0, decision rule,
secondary descriptives. Writes results/<phase>/analysis.json and analysis.md. No model calls.

  python -m harness.analyze --phase test --questions questions/final_test.jsonl
"""
from __future__ import annotations

import argparse
import json
import re
import statistics
from collections import defaultdict
from pathlib import Path

from .common import DATA, ROOT
from .stats import accuracy, decide, ledger_by_tag, paired_bootstrap, per_question, percentile

ABSTAIN = re.compile(r"nothing relevant found|information provided is not enough|not enough information|no relevant", re.I)


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.open() if l.strip()] if p.exists() else []


def main(phase: str, qpath: str) -> None:
    out = ROOT / "results" / phase
    qs = {q["id"]: q for q in _jl(Path(qpath))}
    verd = {r["key"]: r["verdict"] == "PASS" for r in _jl(out / "judge.jsonl")}
    rows: dict[str, list[dict]] = {"steroid": [], "mem0": []}
    for arm in rows:
        for f in out.glob(f"{arm}_*_r*.jsonl"):
            if "ingest" not in f.name:
                rows[arm] += [r for r in _jl(f) if r["qid"] in qs]
    led = ledger_by_tag(DATA / "ledgers")
    res: dict = {"phase": phase, "n_questions": len(qs), "arms": {}}
    scores = {}
    for arm, rs in rows.items():
        vs = [{"qid": r["qid"], "run": r["run"], "pass": (not r["failed"]) and verd.get(f"{arm}:{r['unit']}:{r['qid']}:r{r['run']}", False)} for r in rs]
        sc = per_question(vs)
        scores[arm] = sc
        acc = accuracy(sc, {q: qs[q]["class"] for q in sc})
        by_unit = defaultdict(list)
        for q, v in sc.items():
            by_unit[qs[q]["unit"]].append(v)
        answerable = [r for r in rs if qs[r["qid"]]["class"] != "unanswerable"]
        abst = sum(1 for r in answerable if ABSTAIN.search(r.get("answer") or "")) / max(1, len(answerable))
        secs = [r["secs"] for r in rs]
        if arm == "steroid":
            usd = [r["usage"]["usd"] for r in rs]
            tin = [r["usage"]["in"] for r in rs]
        else:
            usd = [led.get(f"mem0ans:{r['unit']}:{r['qid']}:r{r['run']}", {"usd": 0})["usd"] for r in rs]
            tin = [led.get(f"mem0ans:{r['unit']}:{r['qid']}:r{r['run']}", {"in": 0})["in"] for r in rs]
        res["arms"][arm] = {"accuracy": acc["overall"], "n": acc["n"], "by_class": acc["by_class"],
                            "by_unit": {u: {"acc": statistics.fmean(v), "n": len(v)} for u, v in sorted(by_unit.items())},
                            "answers": len(rs), "failed_runs": sum(r["failed"] for r in rs),
                            "abstain_rate_on_answerable": abst, "secs_p50": percentile(secs, 50), "secs_p95": percentile(secs, 95),
                            "answer_usd_per_q": statistics.fmean(usd), "answer_input_tokens_per_q": statistics.fmean(tin)}
    boot = paired_bootstrap(scores["steroid"], scores["mem0"])
    res["paired"] = boot
    res["decision"] = decide(boot)
    (out / "analysis.json").write_text(json.dumps(res, indent=1))
    S, M = res["arms"]["steroid"], res["arms"]["mem0"]
    L = [f"# Pre-registered analysis: phase `{phase}` ({len(qs)} questions x 3 runs per arm)", "",
         f"**Decision (pre-registered rule): {res['decision']}**", "",
         f"- Steroid accuracy: {S['accuracy']:.1%}   |   Mem0 accuracy: {M['accuracy']:.1%}",
         f"- Paired difference (Steroid - Mem0): {boot['diff'] * 100:+.1f} points, 95% CI [{boot['ci_lo'] * 100:+.1f}, {boot['ci_hi'] * 100:+.1f}], "
         f"n={boot['n']} questions ({boot['discordant']} with different per-question scores)", "",
         "| | Steroid | Mem0 |", "|---|---|---|"]
    for c in sorted(S["by_class"]):
        L.append(f"| {c} (n={S['by_class'][c]['n']}) | {S['by_class'][c]['acc']:.1%} | {M['by_class'][c]['acc']:.1%} |")
    L += [f"| answerable questions where it said nothing was found | {S['abstain_rate_on_answerable']:.1%} | {M['abstain_rate_on_answerable']:.1%} |",
          f"| failed runs (timeouts etc., scored wrong) | {S['failed_runs']} | {M['failed_runs']} |",
          f"| latency p50 / p95 (s) | {S['secs_p50']:.0f} / {S['secs_p95']:.0f} | {M['secs_p50']:.0f} / {M['secs_p95']:.0f} |",
          f"| answer-side cost per question | ${S['answer_usd_per_q']:.4f} | ${M['answer_usd_per_q']:.4f} |",
          f"| answer-side input tokens per question | {S['answer_input_tokens_per_q']:.0f} | {M['answer_input_tokens_per_q']:.0f} |", "",
          "| unit | Steroid | Mem0 |", "|---|---|---|"]
    for u in S["by_unit"]:
        L.append(f"| {u} (n={S['by_unit'][u]['n']}) | {S['by_unit'][u]['acc']:.1%} | {M['by_unit'][u]['acc']:.1%} |")
    (out / "analysis.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--phase", required=True)
    ap.add_argument("--questions", required=True)
    a = ap.parse_args()
    main(a.phase, a.questions)
