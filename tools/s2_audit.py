"""Study 2 judge audit (PREREGISTRATION-2 §6, as study 1): a seeded blind 20% sample of the gpt-4o-judged Steroid 0.4.4 answers
(date questions excluded: rule-scored), keys replaced by audit2|NNNN, graded by a cross-family panel (three non-Claude models via Copilot,
tools/copilot_judge.sh, same RULES.md as study 1); majority vs the judge.

  python -m tools.s2_audit prep      -> chunks in <qverify>/judge/in_audit2/, key map results/s2test/audit_keymap.json
  python -m tools.s2_audit collect   -> results/s2test/audit.json
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

from harness.common import DATA, ROOT
from harness.s2_judge import OUT as SAME_BATCH, PHASE, answer_rows

QV = Path(os.environ.get("BENCH_QVERIFY_DIR") or (DATA / "qverify")) / "judge"
TAG = "audit2" if PHASE == "s2test" else f"audit-{PHASE}"   # chunk folder in_<TAG>/, panel outputs out_<TAG>-<model>/
IN = QV / f"in_{TAG}"
PANEL = ("gpt-6.1-sol", "gemini-4-argon", "kimi-k3")
KEYMAP = ROOT / "results" / PHASE / "audit_keymap.json"
SEED = "study2-audit-20261207"
CHUNK = 80


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.open() if l.strip()] if p.exists() else []


def prep(qpath: str = "questions/final_test.jsonl") -> None:
    qmap = {q["id"]: q for q in _jl(ROOT / qpath)}
    verd = {r["key"]: r for r in _jl(SAME_BATCH)}
    rows = answer_rows(set(qmap))["s044"]
    pool = []
    for r in rows:
        k = f"s044:{r['unit']}:{r['qid']}:r{r['run']}"
        v = verd.get(k)
        if r["failed"] or v is None or v["raw"].startswith("rule:"):
            continue
        pool.append((k, r, v["verdict"]))
    pool.sort(key=lambda x: hashlib.sha256(f"{SEED}|{x[0]}".encode()).hexdigest())
    sample = pool[: round(0.2 * len(pool))]
    IN.mkdir(parents=True, exist_ok=True)
    keymap, items = {}, []
    for i, (k, r, jv) in enumerate(sample):
        q = qmap[r["qid"]]
        ak = f"audit2|{i:04d}"
        keymap[ak] = {"key": k, "judge": jv}
        items.append({"key": ak, "kind": "UNANSWERABLE" if q["class"] == "unanswerable" else "ANSWERABLE", "question": q["question"],
                      "correct_answer": q["gold"], "response": r["answer"]})
    for c in range(0, len(items), CHUNK):
        (IN / f"audit2_{c // CHUNK:03d}.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in items[c:c + CHUNK]) + "\n")
    KEYMAP.write_text(json.dumps(keymap, indent=0))
    print(f"pool {len(pool)} judge-scored answers; sample {len(sample)}; chunks {(len(items) + CHUNK - 1) // CHUNK} in {IN}")


def collect() -> dict:
    keymap = json.loads(KEYMAP.read_text())
    votes: dict[str, list[str]] = {k: [] for k in keymap}
    for m in PANEL:
        for f in sorted((QV / f"out_{TAG}-{m}").glob("*.jsonl")):
            for line in f.read_text().splitlines():
                try:
                    o = json.loads(line.strip())
                except ValueError:
                    continue
                if o.get("key") in votes and o.get("verdict") in ("PASS", "FAIL"):
                    votes[o["key"]].append(o["verdict"])
    graded = {k: Counter(v).most_common(1)[0][0] for k, v in votes.items() if len(v) >= 2 and Counter(v).most_common(1)[0][1] >= 2}
    agree = [graded[k] == keymap[k]["judge"] for k in graded]
    dis = [{"audit_key": k, "key": keymap[k]["key"], "judge": keymap[k]["judge"], "panel": graded[k], "votes": votes[k]}
           for k in graded if graded[k] != keymap[k]["judge"]]
    res = {"sample": len(keymap), "graded_by_panel": len(graded), "panel": list(PANEL),
           "agreement": sum(agree) / len(agree) if agree else None,
           "judge_pass_rate": sum(keymap[k]["judge"] == "PASS" for k in graded) / max(1, len(graded)),
           "panel_pass_rate": sum(graded[k] == "PASS" for k in graded) / max(1, len(graded)),
           "votes_per_item": Counter(len(v) for v in votes.values()), "disagreements": dis}
    (ROOT / "results" / PHASE / "audit.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "disagreements"}, default=str), "| disagreements:", len(dis))
    return res


if __name__ == "__main__":
    {"prep": prep, "collect": collect}[sys.argv[1]]()
