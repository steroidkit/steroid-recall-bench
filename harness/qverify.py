"""Blind multi-agent verification of benchmark questions.

Problem: the owner cannot verify questions about other people's repos. Instead, several HETEROGENEOUS agents (different model families)
each answer every question BLIND (question + the raw sessions only; no gold, no class, no evidence pointer). A question is VERIFIED when a
majority of voters independently reach the gold answer.

  python -m harness.qverify pack --set dev          # render each unit's sessions + write blind question batches
  python -m harness.qverify collect --set dev       # judge every voter answer against gold, vote, write questions/verification_<set>.jsonl

Pack layout (inside steroid_client/.orchestrator so panes whose cwd is steroid_client can read it without permission prompts):
  qverify/units/<unit>/INDEX.md            session table (file, date, agent, title)
  qverify/units/<unit>/<file>.md           one rendered session per file
  qverify/batches/<unit>__<set>__<k>.json  {"batch","unit","questions":[{"id","question"}]}   <- BLIND (no gold/class)
  qverify/answers/<voter>/<batch>.jsonl    written by each voter
"""
from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from . import render
from .common import CFG, ROOT

SWE = Path(CFG["paths"]["swe_chat"])
QV = Path("/Users/aaashish/Projects/steroidkit/steroid_client/.orchestrator/qverify")
BATCH = 10
TOOL_CAP = 1500


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.open() if l.strip()] if p.exists() else []


def render_session(ses: dict, meta: dict) -> str:
    out = [f"# Session {meta['session_id'][:8]} | {ses['date']} | {ses['source']} | {ses['title']}", ""]
    for i, (u, a) in enumerate(render.pairs(ses), 1):
        out += [f"## T{i}", f"**USER:** {u}", "", f"**ASSISTANT:** {a[:40000]}", ""]
    return "\n".join(out)


def pack(which: str) -> None:
    man = json.loads((ROOT / "corpus" / "manifest.json").read_text())
    units = {u["id"]: u for u in man["units"]}
    qs = _jl(ROOT / "questions" / f"{which}.jsonl")
    need = sorted({q["unit"] for q in qs})
    for uid in need:
        d = QV / "units" / uid
        if (d / "INDEX.md").exists():
            continue
        d.mkdir(parents=True, exist_ok=True)
        rows = []
        for s in sorted(units[uid]["sessions"], key=lambda s: s["created_at"]):
            ses = render.parse(SWE / s["transcript_path"], s["agent"], s["created_at"])
            name = f"{ses['date']}_{ses['source']}_{s['session_id'][:8]}.md"
            (d / name).write_text(render_session(ses, s), encoding="utf-8")
            rows.append(f"| {name} | {ses['date']} | {ses['source']} | {ses['title'][:70]} | {len(render.pairs(ses))} |")
        (d / "INDEX.md").write_text("# Sessions (one developer, one project)\n\n| file | date | agent | title | turns |\n|---|---|---|---|---|\n" + "\n".join(rows) + "\n")
    bd = QV / "batches"
    bd.mkdir(parents=True, exist_ok=True)
    by: dict[str, list[dict]] = defaultdict(list)
    for q in qs:
        by[q["unit"]].append(q)
    n = 0
    for uid, xs in sorted(by.items()):
        xs.sort(key=lambda q: q["id"])
        for k in range(0, len(xs), BATCH):
            chunk = xs[k:k + BATCH]
            name = f"{uid}__{which}__{k // BATCH}"
            (bd / f"{name}.json").write_text(json.dumps({"batch": name, "unit": uid, "questions": [{"id": q["id"], "question": q["question"]} for q in chunk]}, indent=1))
            n += 1
    print(f"packed {len(need)} units, {len(qs)} questions into {n} blind batches under {QV}")


def pack_a(which: str, size: int = 25) -> None:
    """Stage A batches: question + the evidence PASSAGE (no gold, no class)."""
    qs = [q for q in _jl(ROOT / "questions" / f"{which}.jsonl") if q["class"] != "unanswerable"]
    wins: dict[str, dict] = {}
    for q in qs:
        if q["unit"] not in wins:
            wins[q["unit"]] = {w["wid"]: w for w in _jl(ROOT / "questions" / "windows" / f"{q['unit']}.jsonl")}
    bd = QV / "batches"
    bd.mkdir(parents=True, exist_ok=True)
    by: dict[str, list[dict]] = defaultdict(list)
    for q in qs:
        by[q["unit"]].append(q)
    n = 0
    for uid, xs in sorted(by.items()):
        xs.sort(key=lambda q: q["id"])
        for k in range(0, len(xs), size):
            items = []
            for q in xs[k:k + size]:
                w = wins[uid][q["wid"]]
                items.append({"id": q["id"], "question": q["question"], "passage": {
                    "session_date": w["date"], "session_title": w["title"], "user_message": w["user"],
                    "assistant_text": w["assistant_text"], "tool_calls": w["tool_lines"],
                    # the tool inputs the gold was derived from; the truncated tool_calls lines can omit them
                    "files_edited_by_tool_calls": w["edit_paths"]}})
            name = f"A-{uid}__{which}__{k // size}"
            (bd / f"{name}.json").write_text(json.dumps({"batch": name, "stage": "A", "unit": uid, "questions": items}, indent=1, ensure_ascii=False))
            n += 1
    print(f"stage A: {len(qs)} answerable questions in {n} batches")


SYS_A = ("You answer a question about a developer's past coding session using ONLY the passage provided (a user message, the assistant's reply and "
         "its tool calls). If the passage does not contain the answer, reply exactly: NOT FOUND. Otherwise answer in 40 words or fewer. "
         "For 'when' questions use session_date (YYYY-MM-DD). For 'which file' questions give repo-relative path(s). Never guess.")


async def run_gpt4o(which: str, voter: str = "A-gpt4o", conc: int = 8) -> None:
    """RETIRED (owner rule 2026-12-03: the OpenAI API is only for running the eval). Kept for the record of how A-gpt4o was produced."""
    raise SystemExit("run_gpt4o is retired: the OpenAI API may only be used to run the eval itself")
    from .judge import client
    out = QV / "answers" / voter
    out.mkdir(parents=True, exist_ok=True)
    sem = asyncio.Semaphore(conc)

    async def one(item: dict) -> dict:
        async with sem:
            llm = client("gpt-4o", f"verify:{voter}:{item['id']}")
            a = await llm.generate(system=SYS_A, user=json.dumps({"passage": item["passage"], "question": item["question"]}, ensure_ascii=False), max_tokens=200)
        a = a.strip()
        return {"id": item["id"], "found": a.upper().rstrip(".") != "NOT FOUND", "answer": a}

    for f in sorted((QV / "batches").glob(f"A-*__{which}__*.json")):
        dest = out / (f.stem.removeprefix("A-") + ".jsonl")
        if dest.exists():
            continue
        b = json.loads(f.read_text())
        rows = await asyncio.gather(*(one(i) for i in b["questions"]))
        dest.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows))
    print("gpt-4o voter done for", which)


def pack_b(n_answerable: int = 3) -> None:
    """Stage B: per unit ONE blind full-search batch = all its unanswerable questions (dev+test+spare) + a seeded sample of
    answerable TEST questions that stage A verified (ambiguity check). Order is shuffled so voters cannot tell which is which."""
    import hashlib
    verified = {r["id"] for sset in ("dev", "test", "spare") for r in _jl(ROOT / "questions" / f"verification_{sset}_A.jsonl") if r["verdict"] == "VERIFIED"}
    allq = [q for sset in ("dev", "test", "spare") for q in _jl(ROOT / "questions" / f"{sset}.jsonl")]
    seed = CFG["selection"]["seed"] + "|stageB|"
    by: dict[str, list[dict]] = defaultdict(list)
    for q in allq:
        by[q["unit"]].append(q)
    bd = QV / "batches"
    n = 0
    for uid, xs in sorted(by.items()):
        un = [q for q in xs if q["class"] == "unanswerable"]
        an = sorted([q for q in xs if q["class"] != "unanswerable" and q["id"] in verified], key=lambda q: hashlib.sha256((seed + q["id"]).encode()).hexdigest())[:n_answerable]
        sel = sorted(un + an, key=lambda q: hashlib.sha256((seed + "order|" + q["id"]).encode()).hexdigest())
        name = f"{uid}__sel__0"
        (bd / f"{name}.json").write_text(json.dumps({"batch": name, "stage": "B", "unit": uid, "questions": [{"id": q["id"], "question": q["question"]} for q in sel]}, indent=1))
        n += 1
        print(f"{uid}: {len(un)} unanswerable + {len(an)} answerable = {len(sel)} questions")


STOPW = set("""about after again before being between could would should their there these those where which while with without what when whom whose
have having does doing done into from over under then than that this them they were will your ours also just like each both other another using used uses
decide decided decision change changed changes make made which file files code did why how when where who""".split())


def ua_terms(q: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9_.\-]{5,}", q.lower()) if t not in STOPW}


def ua_check(which: str) -> None:
    """Deterministic 'is it really unanswerable here' check: flag a question if ONE session of its unit contains >= max(3, 60% of) its
    distinctive terms. Unflagged = no session even comes close, so 'not discussed' holds. Flagged ones go to agent review."""
    qs = [q for q in _jl(ROOT / "questions" / f"{which}.jsonl") if q["class"] == "unanswerable"]
    cache: dict[str, dict[str, str]] = {}
    out, flagged = [], 0
    for q in qs:
        u = q["unit"]
        if u not in cache:
            cache[u] = {f.name: f.read_text(errors="replace").lower() for f in (QV / "units" / u).glob("*.md") if f.name != "INDEX.md"}
        T = ua_terms(q["question"])
        best = ("", 0, [])
        for name, txt in cache[u].items():
            hit = sorted(t for t in T if t in txt)
            if len(hit) > best[1]:
                best = (name, len(hit), hit)
        need = max(3, int(0.6 * len(T) + 0.999)) if T else 99
        fl = best[1] >= need
        flagged += fl
        out.append({"id": q["id"], "unit": u, "terms": len(T), "best_session": best[0], "best_hits": best[1], "hit_terms": best[2][:8], "flagged": fl})
    (ROOT / "questions" / f"verification_{which}_UA.jsonl").write_text("\n".join(json.dumps(r) for r in out))
    print(f"{which}: {len(qs)} unanswerable, {flagged} flagged for agent review, {len(qs) - flagged} clear")


def assemble(dev: list[dict], test: list[dict], spare: list[dict], ok) -> tuple[list[dict], list[dict], list[dict], list[tuple]]:
    """Drop questions failing verification; replace each from VERIFIED spare questions (same unit+class first, then same class).
    Returns (final_dev, final_test, unused_spare, replacements[(dropped_id, replacement_id|None)])."""
    import hashlib
    seed = CFG["selection"]["seed"] + "|replace|"
    pool = sorted([q for q in spare if ok(q)], key=lambda q: hashlib.sha256((seed + q["id"]).encode()).hexdigest())
    used: set[str] = set()
    repl: list[tuple] = []

    def fix(qs: list[dict]) -> list[dict]:
        out = []
        for q in qs:
            if ok(q):
                out.append(q)
                continue
            pick = next((c for c in pool if c["id"] not in used and c["unit"] == q["unit"] and c["class"] == q["class"]), None) \
                or next((c for c in pool if c["id"] not in used and c["class"] == q["class"]), None)
            if pick:
                used.add(pick["id"])
                out.append(pick)
            repl.append((q["id"], pick["id"] if pick else None))
        return out

    fd, ft = fix(dev), fix(test)
    return fd, ft, [q for q in spare if q["id"] not in used], repl


def finalize() -> None:
    import hashlib
    A = {r["id"]: r for sset in ("dev", "test", "spare") for r in _jl(ROOT / "questions" / f"verification_{sset}_A.jsonl")}
    B = {r["id"]: r for r in _jl(ROOT / "questions" / "verification_sel_B.jsonl")}

    def ok(q: dict) -> bool:
        if q["class"] == "unanswerable":
            return B.get(q["id"], {}).get("verdict") == "VERIFIED"
        return A.get(q["id"], {}).get("verdict") == "VERIFIED" and B.get(q["id"], {}).get("verdict") in (None, "VERIFIED")

    sets = {n: _jl(ROOT / "questions" / f"{n}.jsonl") for n in ("dev", "test", "spare")}
    fd, ft, sp, repl = assemble(sets["dev"], sets["test"], sets["spare"], ok)

    def tag(q: dict) -> dict:
        a, b = A.get(q["id"]), B.get(q["id"])
        v = {}
        if a:
            v["stage_a"] = {"voters": a["voters"], "pass": a["pass"], "voter_names": sorted(k[2:] for k in a["per_voter"])}
        if b:
            v["stage_b_blind_search"] = {"voters": b["voters"], "pass": b["pass"]}
        return {**q, "verification": v}

    out = {"final_dev": fd, "final_test": ft}
    hashes = {}
    for name, xs in out.items():
        p = ROOT / "questions" / f"{name}.jsonl"
        p.write_text("\n".join(json.dumps(tag(x), ensure_ascii=False) for x in sorted(xs, key=lambda x: x["id"])))
        hashes[name] = {"n": len(xs), "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        ans = [x for x in xs if x["class"] != "unanswerable"]
        print(f"{name}: {len(xs)} questions {dict(Counter(x['class'] for x in xs))} | body-only(answerable) {sum(x['tags']['body_only'] for x in ans)}/{len(ans)}")
    hashes["final_test_question_hashes"] = sorted(hashlib.sha256((x["question"] + "||" + x["gold"]).encode()).hexdigest() for x in ft)
    (ROOT / "questions" / "FINAL_HASHES.json").write_text(json.dumps(hashes, indent=1))
    (ROOT / "questions" / "final_spare_unused.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in sp))
    print("dropped:", [d for d, r in repl], "\nreplaced by:", [r for d, r in repl], "| spare left:", len(sp))
    (ROOT / "questions" / "final_changes.json").write_text(json.dumps(repl))


def parse_objects(text: str) -> list[dict]:
    """Tolerant reader: JSONL, or several JSON objects on one line, or wrapped in prose/code fences."""
    dec, i, out = json.JSONDecoder(), 0, []
    while True:
        j = text.find("{", i)
        if j < 0:
            return out
        try:
            obj, end = dec.raw_decode(text, j)
            if isinstance(obj, dict):
                out.append(obj)
            i = end
        except ValueError:
            i = j + 1


EXCLUDED_VOTERS = {"A-gpt4o", "A-copilot-grok-4.7", "B-copilot-grok-4.7"}   # grok stopped early to save the coding budget (2026-12-03)   # OpenAI API is reserved for running the eval itself (owner rule 2026-12-03); kept on disk, not voted
JUDGE_RULES = """You are grading whether a RESPONSE gives the same answer as the CORRECT ANSWER to a QUESTION about a developer's past coding sessions.
Rules:
- PASS if the response states the core fact the question asks for (the date, the file, the decision, the number, the name...), even in different words,
  even if it adds extra detail, and even if it omits extra clauses of the correct answer that the question did not ask for.
- FAIL if the core fact is missing, different, or contradicted.
- If the question is ANSWERABLE (correct answer is a specific fact): a response that declines, says it does not know, or says NOT FOUND is FAIL.
- If the question is UNANSWERABLE (correct answer says it was not discussed): a response that says NOT FOUND / not available is PASS; any specific answer is FAIL.
- For file questions, the main file named in the correct answer must appear in the response (paths may be shortened to the file name).
- For date questions, the date must match exactly (YYYY-MM-DD)."""


def export_judge(which: str, stage: str, chunk: int = 120) -> int:
    """Write judge items (voter answer + gold) for every non-excluded voter to <QV>/judge/in/ for a non-API judge. Skips already-judged keys."""
    qs = ({q["id"]: q for sset in ("dev", "test", "spare") for q in _jl(ROOT / "questions" / f"{sset}.jsonl")} if which == "sel"
          else {q["id"]: q for q in _jl(ROOT / "questions" / f"{which}.jsonl")})
    done = set(_verdicts_in(QV / "judge" / "out_gpt")) | set(_verdicts_in(QV / "judge" / "out_det")) | \
        {r["key"] for f in (QV / "judge" / "in").glob("*.jsonl") for r in parse_objects(f.read_text(errors="replace")) if "key" in r}
    items, det_rows = [], []
    for voter, recs in load_answers(which, stage).items():
        for qid, r in recs.items():
            q = qs.get(qid)
            if not q or (stage == "A" and q["class"] == "unanswerable"):
                continue
            key = f"{which}|{voter}|{qid}"
            a = r.get("answer") or ""
            dv = det_verdict(q["class"], q["gold"], a, r.get("found", True), (q.get("evidence") or {}).get("session_span"))
            if dv:                      # rule-judged answers are recomputed every time (free, uniform for all voters)
                det_rows.append({"key": key, "verdict": dv})
                continue
            if key in done:
                continue
            if not r.get("found", True) or not a.strip():
                a = "NOT FOUND"
            items.append({"key": key, "kind": "UNANSWERABLE" if q["class"] == "unanswerable" else "ANSWERABLE",
                          "question": q["question"], "correct_answer": q["gold"], "response": a[:600]})
    dd = QV / "judge" / "out_det"
    dd.mkdir(parents=True, exist_ok=True)
    (dd / f"{which}_{stage}.jsonl").write_text("\n".join(json.dumps(r) for r in det_rows))
    d = QV / "judge" / "in"
    d.mkdir(parents=True, exist_ok=True)
    (QV / "judge" / "out").mkdir(parents=True, exist_ok=True)
    n0 = len(list(d.glob("*.jsonl")))
    for k in range(0, len(items), chunk):
        (d / f"{which}_{stage}_{n0 + k // chunk:03d}.jsonl").write_text("\n".join(json.dumps(i, ensure_ascii=False) for i in items[k:k + chunk]))
    (QV / "judge" / "RULES.md").write_text(JUDGE_RULES)
    print(f"{which}/{stage}: {len(det_rows)} judged by rule; {len(items)} need an LLM judge ({(len(items) + chunk - 1) // chunk} chunk(s))")
    return len(items)


PATH_RE = re.compile(r"[A-Za-z0-9_.\-/]+\.[A-Za-z0-9]{1,6}")
DATE_RE = re.compile(r"20\d\d-\d\d-\d\d")
ABSTAIN_RE = re.compile(r"^\s*(not found|n/?a|unknown|i don'?t know)\b", re.I)


def det_verdict(cls: str, gold: str, answer: str, found, span: list[str] | None = None) -> str | None:
    """Rules that need no model. Returns PASS/FAIL, or None when an LLM judge is needed (free-text decision/fact answers)."""
    a = (answer or "").strip()
    abstained = found is False or not a or bool(ABSTAIN_RE.match(a))
    if cls == "unanswerable":
        return "PASS" if abstained else "FAIL"
    if abstained:
        return "FAIL"
    if cls == "temporal":
        if span:   # same rule as the eval: every date named must lie within the evidence session's span
            ds = DATE_RE.findall(a)
            return "PASS" if ds and all(span[0] <= d <= span[1] for d in ds) else "FAIL"
        g = DATE_RE.search(gold)
        return ("PASS" if g.group(0) in a else "FAIL") if g else None
    if cls == "tool-input":
        m = PATH_RE.search(gold)
        if not m:
            return None
        base = m.group(0).rstrip(".").split("/")[-1].lower()
        return "PASS" if base in a.lower() else "FAIL"
    return None


def _verdicts_in(d: Path) -> dict[str, str]:
    return {r["key"]: str(r["verdict"]).upper() for f in d.glob("*.jsonl")
            for r in parse_objects(f.read_text(errors="replace")) if "key" in r and "verdict" in r} if d.exists() else {}


def combine_verdicts(claude: dict, gpt: dict, tie: dict, det: dict | None = None) -> tuple[dict[str, str], list[str]]:
    """Final verdict per voter answer: deterministic rule if one applies; otherwise the GPT judge's PASS is final; a GPT FAIL needs
    the Claude judge to agree (second opinion, so a good question is not dropped on one judge's word); if they disagree the Gemini
    tie-breaker decides. Keys still waiting for a judge are returned as 'pending'."""
    det = det or {}
    out, pending = dict(det), []
    for k in (set(claude) | set(gpt)) - set(det):
        c, g = claude.get(k), gpt.get(k)
        if g == "PASS":
            out[k] = "PASS"
        elif g == "FAIL":
            if c is None:
                pending.append(k)
            elif c == "FAIL":
                out[k] = "FAIL"
            elif k in tie:
                out[k] = tie[k]
            else:
                pending.append(k)
        else:
            pending.append(k)
    return out, sorted(pending)


def file_verdicts() -> dict[str, str]:
    j = QV / "judge"
    v, _ = combine_verdicts(_verdicts_in(j / "out"), _verdicts_in(j / "out_gpt"), _verdicts_in(j / "out_gemini"), _verdicts_in(j / "out_det"))
    return v


def export_second_opinion(chunk: int = 150) -> int:
    """Items the GPT judge FAILED that have no Claude verdict yet -> judge/in_second/ (Claude judge)."""
    j = QV / "judge"
    claude, gpt = _verdicts_in(j / "out"), _verdicts_in(j / "out_gpt")
    items = {r["key"]: r for f in (j / "in").glob("*.jsonl") for r in parse_objects(f.read_text(errors="replace")) if "key" in r}
    rows = [items[k] for k, v in sorted(gpt.items()) if v == "FAIL" and k not in claude and k in items]
    d = j / "in_second"
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.jsonl"):
        f.unlink()
    for k in range(0, len(rows), chunk):
        (d / f"second_{k // chunk:03d}.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows[k:k + chunk]))
    print(f"GPT-FAILed answers needing a Claude second opinion: {len(rows)}")
    return len(rows)


def export_disputes(chunk: int = 150) -> int:
    """GPT FAIL vs Claude PASS with no tie-break yet -> judge/in_tie/ (Gemini)."""
    j = QV / "judge"
    claude, gpt, tie = _verdicts_in(j / "out"), _verdicts_in(j / "out_gpt"), _verdicts_in(j / "out_gemini")
    items = {r["key"]: r for f in (j / "in").glob("*.jsonl") for r in parse_objects(f.read_text(errors="replace")) if "key" in r}
    rows = [items[k] for k in sorted(gpt) if gpt[k] == "FAIL" and claude.get(k) == "PASS" and k not in tie and k in items]
    d = j / "in_tie"
    d.mkdir(parents=True, exist_ok=True)
    for f in d.glob("*.jsonl"):
        f.unlink()
    for k in range(0, len(rows), chunk):
        (d / f"tie_{k // chunk:03d}.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows[k:k + chunk]))
    print(f"disputed (GPT FAIL, Claude PASS) needing a tie-break: {len(rows)}")
    return len(rows)


def load_answers(which: str, stage: str = "A") -> dict[str, dict[str, dict]]:
    """voter -> question id -> answer record. Voters are directories named A-<name> (stage A) or B-<name> (stage B)."""
    out: dict[str, dict[str, dict]] = {}
    for vdir in sorted((QV / "answers").glob(f"{stage}-*")):
        for f in vdir.glob(f"*__{which}__*.jsonl"):
            if vdir.name in EXCLUDED_VOTERS:
                continue
            for r in parse_objects(f.read_text(errors="replace")):
                if "id" in r:
                    out.setdefault(vdir.name, {})[r["id"]] = r
    return out


def vote_b(statuses: list[str]) -> dict:
    """Stage B has few voters, so unanimity: every answering voter must PASS and at least 2 must have answered."""
    n = sum(1 for x in statuses if x != "MISSING")
    p = sum(1 for x in statuses if x == "PASS")
    return {"voters": n, "pass": p, "verdict": "TOO_FEW_VOTES" if n < 2 else ("VERIFIED" if p == n else "REJECTED")}


def vote(statuses: list[str]) -> dict:
    """PASS (matches gold / correctly NOT FOUND), FAIL, MISSING per voter. >= 3 answered: strict majority. Exactly 2 answered: both must PASS
    (a 2-voter 'majority' is meaningless). Fewer: too few votes."""
    n = sum(1 for s in statuses if s != "MISSING")
    p = sum(1 for s in statuses if s == "PASS")
    if n >= 3:
        verdict = "VERIFIED" if p * 2 > n else "REJECTED"
    elif n == 2:
        verdict = "VERIFIED" if p == 2 else "REJECTED"
    else:
        verdict = "TOO_FEW_VOTES"
    return {"voters": n, "pass": p, "verdict": verdict}


async def collect(which: str, stage: str = "A", api_judge: bool = False) -> None:
    if which == "sel":   # stage B: any question id that appears in a stage B batch
        qs = {q["id"]: q for sset in ("dev", "test", "spare") for q in _jl(ROOT / "questions" / f"{sset}.jsonl")}
    else:
        qs = {q["id"]: q for q in _jl(ROOT / "questions" / f"{which}.jsonl")}
    ans = load_answers(which, stage)
    if stage == "A":   # stage A covers answerable questions only
        qs = {k: q for k, q in qs.items() if q["class"] != "unanswerable"}
    else:
        asked = {i for recs in ans.values() for i in recs}
        qs = {k: q for k, q in qs.items() if k in asked}
    items = []
    for voter, recs in ans.items():
        for qid, r in recs.items():
            if qid not in qs:
                continue
            q = qs[qid]
            a = r.get("answer") or ("NOT FOUND" if not r.get("found") else "")
            if q["class"] == "unanswerable":
                a = "NOT FOUND" if not r.get("found") else a   # found=true on an unanswerable question = a (wrong) answer
            items.append({"key": f"{voter}|{qid}", "qtype": q["class"], "question": q["question"], "gold": q["gold"], "answer": a})
    if api_judge:   # legacy path (OpenAI API) - not allowed for verification any more
        from .judge import judge_many
        out = ROOT / "questions" / f"verify_judge_{which}_{stage}.jsonl"
        await judge_many(items, out, f"verify-{which}-{stage}")
        J = {r["key"]: r["verdict"] for r in _jl(out)}
    else:
        FV = file_verdicts()
        J = {}
        for it in items:
            voter, qid = it["key"].split("|", 1)
            v = FV.get(f"{which}|{voter}|{qid}")
            if v:
                J[it["key"]] = v
        unjudged = sum(1 for it in items if it["key"] not in J)
        if unjudged:
            print(f"WARNING: {unjudged} voter answers have no verdict yet (run export-judge + the judge agents)")
    res, summ = [], Counter()
    for qid, q in sorted(qs.items()):
        per = {v: ("PASS" if J.get(f"{v}|{qid}") == "PASS" else ("FAIL" if f"{v}|{qid}" in J else "MISSING")) for v in ans}
        vt = (vote_b if stage == "B" else vote)(list(per.values()))
        res.append({"id": qid, "class": q["class"], "unit": q["unit"], **vt, "per_voter": per,
                    "voter_answers": {v: (ans[v].get(qid, {}).get("answer") or "")[:200] for v in ans}})
        summ[vt["verdict"]] += 1
    (ROOT / "questions" / f"verification_{which}_{stage}.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in res))
    per_voter = {v: (sum(1 for r in res if r["per_voter"][v] == "PASS"), sum(1 for r in res if r["per_voter"][v] != "MISSING")) for v in ans}
    print("verdicts:", dict(summ))
    print("per voter agreement with gold (pass/answered):", {v: f"{p}/{n}" for v, (p, n) in per_voter.items()})
    byc = defaultdict(Counter)
    for r in res:
        byc[r["class"]][r["verdict"]] += 1
    print("by class:", {c: dict(v) for c, v in byc.items()})


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["pack", "pack-a", "pack-b", "gpt4o", "collect", "ua-check", "finalize", "export-judge", "export-disputes", "export-second"])
    ap.add_argument("--set", default="dev")
    ap.add_argument("--stage", default="A")
    a = ap.parse_args()
    {"pack": lambda: pack(a.set), "pack-a": lambda: pack_a(a.set), "gpt4o": lambda: asyncio.run(run_gpt4o(a.set)),
     "collect": lambda: asyncio.run(collect(a.set, a.stage)), "ua-check": lambda: ua_check(a.set), "pack-b": lambda: pack_b(), "finalize": lambda: finalize(), "export-judge": lambda: export_judge(a.set, a.stage), "export-disputes": lambda: export_disputes(), "export-second": lambda: export_second_opinion()}[a.cmd]()
