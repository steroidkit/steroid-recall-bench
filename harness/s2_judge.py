"""Study 2 judging (PREREGISTRATION-2 §6): the three answer sets on the 300 test questions are judged in ONE batch, interleaved in a seeded order,
with study 1's frozen judge prompt and notes:  s044 = Steroid 0.4.4 (results/s2test), s042 = Steroid 0.4.2 and mem0 = Mem0 (results/test, study 1).
Date questions are scored by rule. Failed runs are not judged (they count as wrong in the analysis). Resumable.

  python -m harness.s2_judge --questions questions/final_test.jsonl        (logging proxy on :8899 with the s2judge ledger)
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path

from .common import ROOT
from .judge import judge_many
from .stats import temporal_verdict

# BENCH_PHASE: the phase holding the build under test (default s2test = our 0.4.4 run; use your own, e.g. s2mine, to test another build)
PHASE = os.environ.get("BENCH_PHASE", "s2test")
SOURCES = {"s044": (PHASE, "steroid"), "s042": ("test", "steroid"), "mem0": ("test", "mem0")}
OUT = ROOT / "results" / PHASE / "judge_same_batch.jsonl"
SEED = "study2-judge-20261207"


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.open() if l.strip()] if p.exists() else []


def answer_rows(qids: set[str], root: Path = ROOT) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for label, (phase, arm) in SOURCES.items():
        rows = []
        for f in sorted((root / "results" / phase).glob(f"{arm}_*_r*.jsonl")):
            if "ingest" not in f.name:
                rows += [r for r in _jl(f) if r["qid"] in qids]
        out[label] = rows
    return out


def items_for(rows: dict[str, list[dict]], qmap: dict) -> list[dict]:
    items = []
    for label, rs in rows.items():
        for r in rs:
            q = qmap[r["qid"]]
            items.append({"key": f"{label}:{r['unit']}:{r['qid']}:r{r['run']}", "qtype": q["class"], "question": q["question"], "gold": q["gold"],
                          "answer": None if r["failed"] else r["answer"],
                          "span": (q.get("evidence") or {}).get("session_span") if q["class"] == "temporal" else None})
    items.sort(key=lambda it: hashlib.sha256(f"{SEED}|{it['key']}".encode()).hexdigest())   # interleave the arms
    return items


def rule_judge(items: list[dict], out: Path) -> int:
    done = {r["key"] for r in _jl(out)}
    n = 0
    with out.open("a") as f:
        for it in items:
            if it.get("span") and it["answer"] and it["key"] not in done:
                f.write(json.dumps({"key": it["key"], "verdict": "PASS" if temporal_verdict(it["answer"], it["span"]) else "FAIL",
                                    "raw": "rule: date within session span"}) + "\n")
                n += 1
    return n


async def main(qpath: str, expect_runs: int = 3) -> None:
    qmap = {q["id"]: q for q in _jl(Path(qpath))}
    rows = answer_rows(set(qmap))
    for label, rs in rows.items():   # refuse to judge an incomplete set: the comparison needs every run of every arm
        if len(rs) != len(qmap) * expect_runs:
            raise SystemExit(f"{label}: {len(rs)} answers, expected {len(qmap) * expect_runs}; run/collect first")
    items = items_for(rows, qmap)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    print("rule-judged:", rule_judge(items, OUT), flush=True)
    await judge_many([i for i in items if i["answer"] and not i.get("span")], OUT, "s2judge" if PHASE == "s2test" else f"{PHASE}-judge")
    print("judged:", len(_jl(OUT)), "verdicts in", OUT, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--questions", required=True)
    ap.add_argument("--runs", type=int, default=3)
    a = ap.parse_args()
    asyncio.run(main(a.questions, a.runs))
