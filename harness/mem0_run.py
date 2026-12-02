"""Step 5: Mem0 runner. THEIR client (Mem0Client), THEIR answer prompt, gpt-4o, top_k 200, through the logging proxy.

Ingest: one Mem0 user_id per unit, sessions in date order, pairs in order, "[session title · agent · date]" header (Option A).
Ask:    search (top_k 200) -> chronological sort (ingest order == session order) -> their answer prompt -> gpt-4o.
Judging is done separately by harness.judge (same judge for both arms). Everything resumable.
"""
from __future__ import annotations

import asyncio
import json
import re
import sys
import time
from pathlib import Path

from . import render
from .common import CFG, DATA, check_cap
from .judge import ASKED_ON, client

sys.path.insert(0, CFG["paths"]["mem0_harness"])
from benchmarks.common.mem0_client import Mem0Client, format_search_results  # noqa: E402
from benchmarks.longmemeval.prompts import get_answer_generation_prompt  # noqa: E402

SWE = Path(CFG["paths"]["swe_chat"])
HOST, TOP_K = CFG["mem0"]["host"], CFG["mem0"]["top_k"]
CUSTOM_INSTRUCTIONS = " ".join(CFG["mem0"]["custom_instructions"].split())


async def ingest_unit(unit: dict, log: Path) -> dict:
    log.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["key"] for l in log.open()} if log.exists() else set()
    mem0 = Mem0Client(mode="oss", host=HOST)
    stats = {"unit": unit["id"], "adds": 0, "failed": 0, "memories": 0, "skipped": len(done)}
    try:
        for s in sorted(unit["sessions"], key=lambda s: s["created_at"]):
            ses = render.parse(SWE / s["transcript_path"], s["agent"], s["created_at"])
            for i, msgs in enumerate(render.mem0_pairs(ses)):
                key = f"{s['session_id']}:{i}"
                if key in done:
                    continue
                if stats["adds"] % 50 == 0:
                    check_cap()
                t0 = time.time()
                r = await mem0.add(msgs, user_id=unit["id"], observation_date=ses["date"] or None, custom_instructions=CUSTOM_INSTRUCTIONS,
                                   metadata={"session_id": s["session_id"], "agent": s["agent"], "date": ses["date"], "pair": i})
                ok = r is not None
                n = len(r.get("results", [])) if ok else 0
                with log.open("a") as f:
                    f.write(json.dumps({"key": key, "ok": ok, "memories": n, "secs": round(time.time() - t0, 2)}) + "\n")
                stats["adds"] += 1
                stats["failed"] += int(not ok)
                stats["memories"] += n
    finally:
        await mem0.close()
    return stats


async def ask_unit(unit_id: str, questions: list[dict], run_idx: int, out: Path) -> dict:
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["qid"] for l in out.open()} if out.exists() else set()
    mem0 = Mem0Client(mode="oss", host=HOST)
    stats = {"unit": unit_id, "asked": 0, "failed": 0}
    try:
        for q in questions:
            if q["id"] in done:
                continue
            if stats["asked"] % 10 == 0:
                check_cap()
            rec = {"qid": q["id"], "unit": unit_id, "run": run_idx, "question": q["question"], "failed": False}
            t0 = time.time()
            try:
                res = await mem0.search(q["question"], unit_id, top_k=TOP_K)
                fmt, _ = format_search_results(res)
                rec["search_ms"] = round((time.time() - t0) * 1000)
                if not fmt:
                    raise RuntimeError("search returned no memories (server error or empty store)")
                chrono = sorted(fmt, key=lambda x: x.get("created_at") or "")
                prompt = get_answer_generation_prompt(question=q["question"], search_results=chrono, question_date=ASKED_ON)
                llm = client(CFG["models"]["answer"], f"mem0ans:{unit_id}:{q['id']}:r{run_idx}")
                ans = await llm.generate(system="", user=prompt)
                ans = re.sub(r"[<\[]mem_thinking[>\]].*?[<\[]/mem_thinking[>\]]", "", ans, flags=re.DOTALL).strip()
                if "ANSWER:" in ans:
                    ans = ans.rsplit("ANSWER:", 1)[-1].strip()
                rec.update({"answer": ans, "memories": len(fmt), "prompt_chars": len(prompt)})
            except Exception as exc:  # recorded as a failure, never silently dropped
                rec.update({"failed": True, "error": repr(exc)[:300], "answer": None})
            rec["secs"] = round(time.time() - t0, 1)
            with out.open("a") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            stats["asked"] += 1
            stats["failed"] += int(rec["failed"])
    finally:
        await mem0.close()
    return stats
