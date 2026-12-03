"""Step 4: Steroid runner (public v0.4.2 binary, gpt-4o through OpenCode, MCP recall_memory like a real agent).

One sandbox HOME per unit (placed native transcripts, indexed once, OpenCode pinned to gpt-4o). Questions run sequentially
per unit (so OpenCode's own cost/token records attribute exactly to each question) and units run in parallel.
Records per question: answer, hits (cited sessions), wall time, tokens + $ per model call ("steps") from OpenCode's DB.
Infra failures (caller didn't respond / rate limit) are retried and logged; timeouts count as failures. Resumable.
"""
from __future__ import annotations

import asyncio
import json
import os
import shutil
import sqlite3
import subprocess
import time
from datetime import timedelta
from pathlib import Path

from . import render
from .common import CFG, DATA, check_cap, openai_key

BIN = Path(CFG["paths"]["steroid_bin"])
OPENCODE = Path(CFG["paths"]["opencode"])
MODEL = CFG["models"]["opencode_model"]
INFRA_MARKERS = ("didn't respond", "didn’t respond", "signed out or unavailable", "rate_limit", "provider.no-route")
TIMEOUT_S = 600


def ctx_for(unit_id: str, run: str) -> dict:
    root = DATA / "sbx" / run / unit_id
    return {"id": unit_id, "root": root, "home": root / "home", "proj": root / "home" / "proj" / unit_id,
            "shims": root / "shims", "db": root / "home" / ".local" / "share" / "opencode" / "opencode.db"}


def env_for(ctx: dict) -> dict:
    e = {k: os.environ[k] for k in ("TERM", "LANG", "USER", "LOGNAME") if k in os.environ}
    h = str(ctx["home"])
    e.update({"HOME": h, "USERPROFILE": h, "TMPDIR": h + "/tmp", "PATH": f"{ctx['shims']}:/usr/bin:/bin:/usr/sbin:/sbin",
              # dataset timestamps are UTC; without this Steroid shows local (IST) dates and evening sessions land a day late
              "TZ": "UTC",
              "STEROID_KEYRING_SERVICE_NAME": f"steroid-bench-{ctx['id']}", "STEROID_TELEMETRY_DISABLED": "1",
              "DO_NOT_TRACK": "1", "STEROID_DISABLE_AUTOUPDATE": "1", "STEROID_EVICT_INPROCESS_SESSIONS": "0",
              "OPENAI_API_KEY": openai_key()})
    return e


def prepare(unit: dict, run: str, rebuild: bool = False) -> dict:
    ctx = ctx_for(unit["id"], run)
    if (ctx["root"] / "READY").exists() and not rebuild:
        return ctx
    if ctx["root"].exists():
        shutil.rmtree(ctx["root"])
    for d in (ctx["home"] / "tmp", ctx["shims"], ctx["home"] / ".config" / "opencode"):
        d.mkdir(parents=True, exist_ok=True)
    (ctx["shims"] / "opencode").symlink_to(OPENCODE)
    # OpenCode's live catalog dropped gpt-4o (2026-11-26): pin it as a custom model with the official prices.
    (ctx["home"] / ".config" / "opencode" / "opencode.json").write_text(json.dumps({
        "model": MODEL, "provider": {"openai": {"models": {"gpt-4o": {
            "name": "GPT-4o (bench pin)", "limit": {"context": 128000, "output": 16384},
            "cost": {"input": 2.5, "output": 10, "cache_read": 1.25}}}}}}))
    proj = render.place_native(unit, ctx["home"])
    t0 = time.time()
    p = subprocess.run([str(BIN), "memory", "build"], cwd=proj, env=env_for(ctx), capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=1800)
    (ctx["root"] / "build.log").write_text(p.stdout + "\n--stderr--\n" + p.stderr)
    nodes = sum(int(x.split("nodes")[0].split()[-1]) for x in p.stdout.splitlines() if " nodes" in x and ":" in x)
    if p.returncode != 0 or nodes == 0:
        raise RuntimeError(f"index build failed for {unit['id']}: rc={p.returncode} nodes={nodes}\n{p.stdout[-500:]}")
    (ctx["root"] / "READY").write_text(json.dumps({"nodes": nodes, "build_secs": round(time.time() - t0, 1)}))
    return ctx


def _rows(ctx: dict) -> dict[str, tuple]:
    if not ctx["db"].exists():
        return {}
    con = sqlite3.connect(f"file:{ctx['db']}?mode=ro", uri=True)
    try:
        return {r[0]: r[1:] for r in con.execute(
            "select id, time_created, cost, tokens_input, tokens_output, tokens_cache_read from session_v2")}
    finally:
        con.close()


def _delta(before: dict, after: dict) -> dict:
    new = sorted(((v[0], k, v) for k, v in after.items() if k not in before))
    # row = (time_created, cost, tokens_input, tokens_output, tokens_cache_read)
    steps = [{"in": v[2], "out": v[3], "cache_read": v[4], "usd": round(v[1], 5)} for _, _, v in new]
    return {"steps": steps, "calls": len(steps), "in": sum(s["in"] for s in steps), "out": sum(s["out"] for s in steps),
            "usd": round(sum(s["usd"] for s in steps), 5)}


def _is_infra(answer: str | None, is_error: bool, usage: dict) -> bool:
    """Infrastructure failure (retried, logged): an MCP error, a caller/provider error marker, no model call at all, or Steroid's own
    caller timeout with ZERO tokens consumed (the model call never completed - seen only under our own rate-limit pressure)."""
    a = (answer or "")
    zero_token_timeout = "timed out after" in a and usage.get("in", 0) == 0
    return is_error or any(m in a for m in INFRA_MARKERS) or usage["calls"] == 0 or zero_token_timeout


async def _call(session, query: str) -> dict:
    t0 = time.time()
    res = await asyncio.wait_for(session.call_tool("recall_memory", {"query": query}), TIMEOUT_S)
    raw = "\n".join(getattr(c, "text", "") for c in (res.content or []))
    try:
        payload = json.loads(raw)
    except ValueError:
        payload = {"answer": raw}
    return {"secs": round(time.time() - t0, 1), "is_error": bool(res.isError), "answer": payload.get("answer") or payload.get("error"),
            "hits": [{k: h.get(k) for k in ("source", "session_id", "turn_index", "session_title", "date")} for h in payload.get("hits", [])]}


async def run_unit(ctx: dict, questions: list[dict], run_idx: int, out: Path, retries: int = 2) -> dict:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from mcp.types import Implementation

    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["qid"] for l in out.open()} if out.exists() else set()
    todo = [q for q in questions if q["id"] not in done]
    stats = {"unit": ctx["id"], "asked": 0, "failed": 0, "skipped": len(done)}
    params = StdioServerParameters(command=str(BIN), args=["mcp-server"], env=env_for(ctx), cwd=str(ctx["proj"]))
    with open(ctx["root"] / "server.log", "a") as errlog:
        async with stdio_client(params, errlog=errlog) as (r, w):
            async with ClientSession(r, w, read_timeout_seconds=timedelta(seconds=TIMEOUT_S + 30),
                                     client_info=Implementation(name="opencode", version="bench")) as s:
                await s.initialize()
                for i, q in enumerate(todo):
                    if i % 10 == 0:
                        check_cap()
                    attempts, rec = [], None
                    for a in range(retries + 1):
                        before = _rows(ctx)
                        try:
                            rec = await _call(s, q["question"])
                            err = None
                        except asyncio.TimeoutError:
                            rec, err = {"secs": TIMEOUT_S, "is_error": True, "answer": None, "hits": []}, "timeout"
                        usage = _delta(before, _rows(ctx))
                        infra = err != "timeout" and _is_infra(rec["answer"], rec["is_error"], usage)
                        attempts.append({"secs": rec["secs"], "usd": usage["usd"], "infra": infra, "error": err})
                        if err == "timeout" or not infra:
                            break
                        await asyncio.sleep(20 * (a + 1))
                    row = {"qid": q["id"], "unit": ctx["id"], "run": run_idx, "question": q["question"], **rec, "usage": usage,
                           "attempts": attempts, "failed": bool(err or infra)}
                    with out.open("a") as f:
                        f.write(json.dumps(row, ensure_ascii=False) + "\n")
                    stats["asked"] += 1
                    stats["failed"] += int(row["failed"])
    return stats


async def run_many(units: list[dict], questions: dict[str, list[dict]], run: str, run_idx: int, out_dir: Path, conc: int = 4) -> list[dict]:
    sem = asyncio.Semaphore(conc)

    async def one(u):
        async with sem:
            ctx = await asyncio.to_thread(prepare, u, run)
            return await run_unit(ctx, questions.get(u["id"], []), run_idx, out_dir / f"steroid_{u['id']}_r{run_idx}.jsonl")

    return await asyncio.gather(*(one(u) for u in units))
