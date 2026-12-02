"""Step 8b: validate drafts -> tag -> closed-book filter -> split -> hash -> review sheet.

  python -m harness.qgen_validate validate          # rule checks + evidence check + dedup + body-only tags -> questions/validated.jsonl
  python -m harness.qgen_validate closedbook        # ask gpt-4o each answerable question WITHOUT memory; flag/dropped if it passes (needs proxy)
  python -m harness.qgen_validate split             # dev 60 / test 300 / rehearsal -> questions/{dev,test,rehearsal}.jsonl + HASHES.json
  python -m harness.qgen_validate sheet             # review sheets (HTML) with evidence, for the owner
"""
from __future__ import annotations

import asyncio
import hashlib
import html
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from . import render
from .common import CFG, ROOT

Q = ROOT / "questions"
SWE = Path(CFG["paths"]["swe_chat"])
CLASSES = {"tool-input", "decision", "fact", "temporal", "unanswerable"}
UNANS_GOLD = "Not discussed in the past conversations; the correct response is that this information is not available."
BANNED = re.compile(r"\b(the session|this session|the conversation above|this window|session id|in this conversation|above conversation)\b", re.I)
STOP = set("about after again before being between could would should their there these those where which while with without".split())


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.open() if l.strip()] if p.exists() else []


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def terms(s: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9_./-]{5,}", s.lower()) if t not in STOP}


def window_text(w: dict) -> str:
    return "\n".join([w["user"], w["assistant_text"], *w["tool_lines"], " ".join(w["edit_paths"])])


def _session_visible(unit: dict) -> dict[str, str]:
    """What a title/prompt-only selector can see for each session: title + all user prompts."""
    vis = {}
    for s in unit["sessions"]:
        ses = render.parse(SWE / s["transcript_path"], s["agent"], s["created_at"])
        vis[s["session_id"]] = ses["title"] + "\n" + "\n".join(t["text"] for t in ses["turns"] if t["role"] == "user")
    return vis


def validate() -> None:
    man = json.loads((ROOT / "corpus" / "manifest.json").read_text())
    ok, rej = [], []
    for unit in man["units"]:
        wins = {w["wid"]: w for w in _jl(Q / "windows" / f"{unit['id']}.jsonl")}
        drafts = _jl(Q / "drafts" / f"{unit['id']}.jsonl")
        if not drafts:
            print(f"{unit['id']}: NO DRAFTS")
            continue
        vis = _session_visible(unit)
        seen: set[str] = set()
        for d in drafts:
            w = wins.get(d.get("wid"))
            why = None
            if w is None:
                why = "unknown wid"
            elif d.get("skip"):
                why = f"skipped by drafter: {d['skip']}"
            else:
                cls, q, g, quote = d.get("class"), (d.get("question") or "").strip(), (d.get("gold") or "").strip(), d.get("gold_quote") or ""
                if cls != w["target_class"] or cls not in CLASSES:
                    why = "class mismatch"
                elif len(q) < 20 or not q.endswith("?"):
                    why = "question too short / not a question"
                elif BANNED.search(q):
                    why = "references the session/window"
                elif len(g.split()) > 45 or not g:
                    why = "gold empty or > 45 words"
                elif _norm(q) in seen:
                    why = "duplicate question"
                elif cls == "unanswerable" and g != UNANS_GOLD:
                    why = "unanswerable gold not canonical"
                elif cls != "unanswerable" and (len(quote) < 8 or _norm(quote) not in _norm(window_text(w))):
                    why = "gold_quote not found verbatim in the evidence"
                elif cls == "temporal" and w["date"] not in g:
                    why = "temporal gold lacks the session date"
                elif cls == "tool-input" and not any(re.split(r"[/\\]", p)[-1].lower() in g.lower() for p in w["edit_paths"]):
                    why = "tool-input gold names none of the edited files"
            if why:
                rej.append({"wid": d.get("wid"), "unit": unit["id"], "why": why})
                continue
            seen.add(_norm(d["question"]))
            gold_terms = terms(d["gold"]) - terms(d["question"]) if d["class"] != "unanswerable" else set()
            vtxt = vis.get(w["session_id"], "").lower() if d["class"] != "unanswerable" else ""
            leaked = sorted(t for t in gold_terms if t in vtxt)
            body_only = bool(gold_terms) and not leaked
            ok.append({"id": f"{unit['id']}:{w['wid'].split('-w')[-1]}", "wid": w["wid"], "unit": unit["id"], "class": d["class"],
                       "question": d["question"].strip(), "gold": d["gold"].strip(),
                       "evidence_sessions": [] if d["class"] == "unanswerable" else [w["session_id"]],
                       "evidence": {"session_id": w["session_id"], "pair": w["pair"], "agent": w["agent"], "date": w["date"],
                                    "title": w["title"], "quote": d.get("gold_quote", ""), "foreign_unit": w["unit"] if d["class"] == "unanswerable" else None},
                       "tags": {"body_only": body_only, "answer_in": d.get("answer_in"), "leaked_terms": leaked[:5], "agent": w["agent"]}})
    (Q / "validated.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in ok))
    (Q / "rejected.jsonl").write_text("\n".join(json.dumps(x) for x in rej))
    print("validated:", len(ok), "| rejected:", len(rej), dict(Counter(r["why"].split(":")[0] for r in rej).most_common(8)))
    print("per class:", dict(Counter(x["class"] for x in ok)))
    ans = [x for x in ok if x["class"] != "unanswerable"]
    print(f"body-only share among answerable: {sum(x['tags']['body_only'] for x in ans)}/{len(ans)} = {sum(x['tags']['body_only'] for x in ans)/max(1,len(ans)):.0%}")


async def closedbook() -> None:
    from .judge import client, judge_many
    items = [x for x in _jl(Q / "validated.jsonl") if x["class"] != "unanswerable"]
    out = Q / "closedbook.jsonl"
    done = {r["id"] for r in _jl(out)}
    sem = asyncio.Semaphore(8)

    async def one(x):
        if x["id"] in done:
            return
        async with sem:
            llm = client(CFG["models"]["answer"], f"closedbook:{x['id']}")
            a = await llm.generate(system="Answer from your own general knowledge only. You have no access to any files or past conversations. "
                                          "If you cannot know the answer, say you don't know.", user=x["question"], max_tokens=300)
        with out.open("a") as f:
            f.write(json.dumps({"id": x["id"], "answer": a}) + "\n")

    await asyncio.gather(*(one(x) for x in items))
    ans = {r["id"]: r["answer"] for r in _jl(out)}
    await judge_many([{"key": k, "qtype": next(x["class"] for x in items if x["id"] == k), "question": next(x["question"] for x in items if x["id"] == k),
                       "gold": next(x["gold"] for x in items if x["id"] == k), "answer": a} for k, a in ans.items()],
                     Q / "closedbook_judge.jsonl", "closedbook")
    v = {r["key"]: r["verdict"] for r in _jl(Q / "closedbook_judge.jsonl")}
    print("closed-book PASS (guessable without memory):", sum(1 for k in ans if v.get(k) == "PASS"), "of", len(ans))


def trim(xs: list[dict], n: int) -> tuple[list[dict], list[dict]]:
    """Proportional (stratified systematic) trim to n: every (unit, class) cell keeps its share. Returns (kept, spare)."""
    cells: dict[tuple, list] = defaultdict(list)
    for x in xs:
        cells[(x["unit"], x["class"])].append(x)
    keyed = []
    for v in cells.values():
        v.sort(key=lambda x: hashlib.sha256((CFG["selection"]["seed"] + "|trim|" + x["id"]).encode()).hexdigest())
        keyed += [((i + 0.5) / len(v), x["id"], x) for i, x in enumerate(v)]
    keyed.sort(key=lambda t: (t[0], t[1]))
    return [t[2] for t in keyed[:n]], [t[2] for t in keyed[n:]]


def split() -> None:
    cb = {r["key"]: r["verdict"] == "PASS" for r in _jl(Q / "closedbook_judge.jsonl")}
    man = json.loads((ROOT / "corpus" / "manifest.json").read_text())
    reh = {u["id"] for u in man["units"] if u["split"] == "rehearsal"}
    allq = [x for x in _jl(Q / "validated.jsonl") if not cb.get(x["id"])]
    dropped = len(_jl(Q / "validated.jsonl")) - len(allq)
    test_pool = [x for x in allq if x["unit"] not in reh]
    rehq = [x for x in allq if x["unit"] in reh]
    # stratified dev: ~1/6 of each (unit, class) cell, at least 1 where the cell has >= 2, by seeded hash
    cells: dict[tuple, list] = defaultdict(list)
    for x in test_pool:
        cells[(x["unit"], x["class"])].append(x)
    dev, test = [], []
    for k, xs in sorted(cells.items()):
        xs.sort(key=lambda x: hashlib.sha256((CFG["selection"]["seed"] + "|split|" + x["id"]).encode()).hexdigest())
        n_dev = max(1, round(len(xs) / 6)) if len(xs) >= 2 else 0
        dev += xs[:n_dev]; test += xs[n_dev:]
    dev, sp_d = trim(dev, 60)
    test, sp_t = trim(test, 300)
    (Q / "spare.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in sp_d + sp_t))
    print(f"spare pool (replacements for dropped questions): {len(sp_d) + len(sp_t)}")
    out = {"dev": dev, "test": test, "rehearsal": rehq}
    hashes = {}
    for name, xs in out.items():
        p = Q / f"{name}.jsonl"
        p.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in sorted(xs, key=lambda x: x["id"])))
        hashes[name] = {"n": len(xs), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        print(f"{name:10} {len(xs):4}  classes {dict(Counter(x['class'] for x in xs))}")
    print(f"dropped as guessable without memory: {dropped}")
    # test questions are published as hashes first (pre-registration), per-question hash lets private ones be revealed later
    hashes["test_question_hashes"] = sorted(hashlib.sha256((x["question"] + "||" + x["gold"]).encode()).hexdigest() for x in test)
    (Q / "HASHES.json").write_text(json.dumps(hashes, indent=1))


def sheet() -> None:
    man = json.loads((ROOT / "corpus" / "manifest.json").read_text())
    for name in ("dev", "test", "rehearsal"):
        qs = _jl(Q / f"{name}.jsonl")
        if not qs:
            continue
        rows = []
        for i, x in enumerate(qs):
            e = x["evidence"]
            rows.append(f"""<div class="q" id="{html.escape(x['id'])}"><div class="h"><b>#{i+1}</b> {html.escape(x['id'])} · <span class="c">{x['class']}</span> · {html.escape(x['unit'])} · body-only: {x['tags']['body_only']}</div>
<p><b>Q:</b> {html.escape(x['question'])}</p><p><b>Gold:</b> {html.escape(x['gold'])}</p>
<p class="ev"><b>Evidence</b> ({e['agent']}, {e['date']}, “{html.escape(e['title'])}”, turn {e['pair']}{', FOREIGN unit ' + e['foreign_unit'] if e.get('foreign_unit') else ''}):<br><i>{html.escape(e['quote'])}</i></p>
<label><input type="radio" name="d-{i}" value="ok"> OK</label> <label><input type="radio" name="d-{i}" value="fix"> Fix</label> <label><input type="radio" name="d-{i}" value="drop"> Drop</label>
<input type="text" size="60" placeholder="note / corrected gold" id="n-{i}"></div>""")
        page = f"""<!doctype html><meta charset="utf-8"><title>Review: {name}</title><style>body{{font:14px system-ui;max-width:900px;margin:20px auto}}
.q{{border:1px solid #ccc;border-radius:6px;padding:10px;margin:10px 0}}.h{{color:#555}}.c{{background:#eef;padding:1px 6px;border-radius:4px}}.ev{{background:#fafafa;padding:6px}}</style>
<h2>Review sheet: {name} ({len(qs)} questions)</h2><p>For each: is the gold right, answerable from that evidence, and not guessable? Mark OK / Fix (write the corrected gold) / Drop. Evidence is the verbatim quote that supports the gold.</p>
{''.join(rows)}<button onclick="exp()">Export decisions (JSON)</button><pre id="o"></pre>
<script>function exp(){{const r=[];document.querySelectorAll('.q').forEach((q,i)=>{{const s=q.querySelector('input[type=radio]:checked');r.push({{id:q.id,decision:s?s.value:null,note:document.getElementById('n-'+i).value}})}});document.getElementById('o').textContent=JSON.stringify(r,null,1)}}</script>"""
        (Q / f"review_{name}.html").write_text(page)
        print("wrote", Q / f"review_{name}.html")


if __name__ == "__main__":
    cmd = sys.argv[1]
    asyncio.run(closedbook()) if cmd == "closedbook" else {"validate": validate, "split": split, "sheet": sheet}[cmd]()
