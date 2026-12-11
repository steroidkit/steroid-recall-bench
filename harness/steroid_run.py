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
from .common import CFG, DATA, ROOT, check_cap, is_study2, openai_key

BIN = Path(CFG["paths"]["steroid_bin"])
OPENCODE = Path(CFG["paths"]["opencode"])
MODEL = CFG["models"]["opencode_model"]
INFRA_MARKERS = ("didn't respond", "didn’t respond", "signed out or unavailable", "rate_limit", "provider.no-route")
TIMEOUT_S = 600
S2 = CFG["study2"]
# 0.4.4 returns this with NO model call when Step 0 finds no candidate at all: a real answer, not an infra failure.
NOTHING_FOUND_044 = "Nothing relevant found in past conversations for this query."


def bin_for(run: str) -> Path:
    return Path(S2["steroid_bin"]) if is_study2(run) else BIN


def ctx_for(unit_id: str, run: str) -> dict:
    s2 = is_study2(run)
    clone = os.environ.get("BENCH_SBX_CLONE") if s2 else None   # APFS clone of sbx/s2 (tools/s2_clone.py): HOME lives in the clone ...
    root = DATA / "sbx" / (clone or (S2["phase_prefix"] if s2 else run)) / unit_id   # study-2 phases share one sandbox per unit
    orig = DATA / "sbx" / S2["phase_prefix"] / unit_id
    # ... but the project path stays the ORIGINAL one: index keys and transcript folders encode it (it is only read, never written)
    proj = (orig if clone else root) / "home" / "proj" / unit_id
    return {"id": unit_id, "root": root, "s2": s2, "bin": bin_for(run), "home": root / "home", "proj": proj,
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
    if ctx.get("s2"):
        e.update({"STEROID_MODEL_PACK": S2["model_pack"], "STEROID_MODEL_PACK_AUTO": "0", "STEROID_STEP0_RERANK": S2["rerank"],
                  # marks the process as the daemon's own: mcp-server must not (re-)register the machine-wide daemon service
                  "STEROID_DAEMON_PROCESS": "1",
                  # onnxruntime 1.32 sends Microsoft telemetry by default on macOS unless this is set before import
                  "ORT_DISABLE_TELEMETRY": "1"})
    return e


def prepare(unit: dict, run: str, rebuild: bool = False) -> dict:
    ctx = ctx_for(unit["id"], run)
    if (ctx["root"] / "READY").exists() and not rebuild:
        return ctx
    if ctx["root"].exists():
        shutil.rmtree(ctx["root"])
    for d in (ctx["home"] / "tmp", ctx["shims"], ctx["home"] / ".config" / "opencode"):
        d.mkdir(parents=True, exist_ok=True)
    (ctx["shims"] / "opencode").symlink_to(Path(S2["opencode"]) if ctx.get("s2") else OPENCODE)
    # OpenCode's live catalog dropped gpt-4o (2026-11-26): pin it as a custom model with the official prices.
    (ctx["home"] / ".config" / "opencode" / "opencode.json").write_text(json.dumps({
        "model": MODEL, "provider": {"openai": {"models": {"gpt-4o": {
            "name": "GPT-4o (bench pin)", "limit": {"context": 128000, "output": 16384},
            "cost": {"input": 2.5, "output": 10, "cache_read": 1.25}}}}}}))
    proj = render.place_native(unit, ctx["home"])
    t0 = time.time()
    if ctx.get("s2"):
        return _prepare_s2(unit, ctx, proj, t0)
    p = subprocess.run([str(BIN), "memory", "build"], cwd=proj, env=env_for(ctx), capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=1800)
    (ctx["root"] / "build.log").write_text(p.stdout + "\n--stderr--\n" + p.stderr)
    nodes = sum(int(x.split("nodes")[0].split()[-1]) for x in p.stdout.splitlines() if " nodes" in x and ":" in x)
    if p.returncode != 0 or nodes == 0:
        raise RuntimeError(f"index build failed for {unit['id']}: rc={p.returncode} nodes={nodes}\n{p.stdout[-500:]}")
    (ctx["root"] / "READY").write_text(json.dumps({"nodes": nodes, "build_secs": round(time.time() - t0, 1)}))
    return ctx


def index_status(ctx: dict, proj: Path) -> dict:
    p = subprocess.run([str(ctx["bin"]), "memory", "status", "--json"], cwd=proj, env=env_for(ctx), capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=300)
    return json.loads(p.stdout)


def study1_index(unit_id: str) -> dict[str, dict[str, tuple]]:
    """What 0.4.2 indexed in study 1 (dates verified 240/240 against the transcripts then): {ide: {session_id: (date, turns)}}."""
    out: dict[str, dict[str, tuple]] = {}
    for phase in ("test", "d1"):
        for meta in sorted((DATA / "sbx" / phase / unit_id / "home" / ".steroid" / "memory").glob("*/*/meta.json")):
            ide = meta.parent.parent.name
            by = json.loads(meta.read_text())["by_line"].values()
            turns: dict[str, int] = {}
            for v in by:
                if v["kind"] == "turn":
                    turns[v["session_id"]] = turns.get(v["session_id"], 0) + 1
            out[ide] = {v["session_id"]: (v["date"], turns.get(v["session_id"], 0)) for v in by if v["kind"] == "session"}
        if out:
            return out
    ref = ROOT / "corpus" / "index_reference.json"   # committed copy, for machines without study 1's sandboxes
    if ref.exists():
        units = json.loads(ref.read_text())["units"]
        return {ide: {sid: tuple(v) for sid, v in d.items()} for ide, d in units.get(unit_id, {}).items()}
    return out


def index_sessions(home: Path) -> dict[str, dict[str, tuple]]:
    """What 0.4.4 indexed: {ide: {session_id: (date, turns)}} from each index's header.json."""
    out: dict[str, dict[str, tuple]] = {}
    for h in sorted((home / ".steroid" / "memory").glob("*/*/header.json")):
        out[h.parent.parent.name] = {sid: (r.get("date"), r.get("turns")) for sid, r in json.loads(h.read_text())["sessions"].items()}
    return out


def session_spans(unit: dict) -> dict[str, tuple[str, str]]:
    """{manifest session_id: (first UTC date, last UTC date)} from the transcripts' top-level record times (study 1's scoring basis)."""
    swe = Path(CFG["paths"]["swe_chat"])
    return {s["session_id"]: tuple(render.parse(swe / s["transcript_path"], s["agent"], s["created_at"])["span"]) for s in unit["sessions"]}


def _span_for(sid: str, spans: dict) -> tuple | None:
    if sid in spans:
        return spans[sid]
    hits = [v for k, v in spans.items() if sid.endswith(k)]   # Codex index ids are rollout-<time>-<session id>
    return hits[0] if len(hits) == 1 else None


def readiness(status: dict, expected: dict, got_sessions: dict, spans: dict | None = None) -> dict:
    """Study-2 gate: same sessions and turn counts per session as study 1's verified 0.4.2 index; every session date inside its
    transcript's UTC span (the date-scoring rule); keyword rows for every turn; vectors 100%. Dates that differ from study 1's
    (0.4.4 dates a session by its last conversational message, 0.4.2 by file time) are listed, not failed, when inside the span."""
    got = {s["ide"]: s for s in status.get("sources", [])}
    problems: list[str] = []
    date_moved: dict[str, tuple] = {}
    for ide, want in expected.items():
        have = got_sessions.get(ide, {})
        if ide not in got:
            problems.append(f"{ide}: no index")
            continue
        if set(have) != set(want):
            problems.append(f"{ide}: sessions differ from study 1 (missing {len(set(want) - set(have))}, extra {len(set(have) - set(want))})")
        moved = sorted(k for k in set(have) & set(want) if have[k][0] != want[k][0])
        bad_date = moved if spans is None else [k for k in moved if not ((sp := _span_for(k, spans)) and sp[0] <= have[k][0] <= sp[1])]
        date_moved.update({k: (want[k][0], have[k][0]) for k in moved if k not in bad_date})
        bad_turns = sorted(k for k in set(have) & set(want) if have[k][1] != want[k][1])
        if bad_date:
            problems.append(f"{ide}: {len(bad_date)} session dates differ from study 1 and lie outside the session span, e.g. {bad_date[0]} {have[bad_date[0]][0]} vs {want[bad_date[0]][0]}")
        if bad_turns:
            problems.append(f"{ide}: {len(bad_turns)} sessions with a different turn count, e.g. {bad_turns[0]} {have[bad_turns[0]][1]} vs {want[bad_turns[0]][1]}")
        st0 = got[ide].get("step0") or {}
        if (st0.get("vector_coverage") or 0) < 1.0:
            problems.append(f"{ide}: vector coverage {st0.get('vector_coverage')}")
        if st0.get("keyword_rows") != got[ide]["turns"]:
            problems.append(f"{ide}: keyword rows {st0.get('keyword_rows')} != turns {got[ide]['turns']}")
    extra = sorted(set(got) - set(expected))
    if extra:
        problems.append(f"indexes not in study 1: {extra}")
    return {"ok": not problems, "problems": problems, "date_differs_from_study1_inside_span": date_moved,
            "sessions": {k: len(v) for k, v in got_sessions.items()}, "turns": {k: v["turns"] for k, v in got.items()},
            "size_kb": {k: v["size_kb"] for k, v in got.items()}, "step0": {k: v.get("step0") for k, v in got.items()}}


def _prepare_s2(unit: dict, ctx: dict, proj: Path, t0: float) -> dict:
    """0.4.4: `memory build` writes the index and runs the vector backfill in the foreground; then the readiness gate must pass."""
    p = subprocess.run([str(ctx["bin"]), "memory", "build"], cwd=proj, env=env_for(ctx), capture_output=True, text=True,
                       stdin=subprocess.DEVNULL, timeout=7200)
    (ctx["root"] / "build.log").write_text(p.stdout + "\n--stderr--\n" + p.stderr)
    ready = readiness(index_status(ctx, proj), study1_index(unit["id"]), index_sessions(ctx["home"]), session_spans(unit))
    if p.returncode != 0 or not ready["ok"]:
        raise RuntimeError(f"index not ready for {unit['id']}: rc={p.returncode} {ready['problems']}\n{p.stdout[-500:]}")
    (ctx["root"] / "READY").write_text(json.dumps({"build_secs": round(time.time() - t0, 1), **ready}))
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


def _is_infra(answer: str | None, is_error: bool, usage: dict, selection: dict | None = None) -> bool:
    """Infrastructure failure (retried, logged): an MCP error, a caller/provider error marker, no model call at all, or Steroid's own
    caller timeout with ZERO tokens consumed (the model call never completed - seen only under our own rate-limit pressure)."""
    a = (answer or "")
    if selection is not None and not is_error and a.strip() == NOTHING_FOUND_044:
        return False   # 0.4.4 Step 0 found no candidate: a real "nothing found" answer with no model call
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
            "hits": [{k: h.get(k) for k in ("source", "session_id", "turn_index", "session_title", "date")} for h in payload.get("hits", [])],
            **({"selection": summarize_selection(payload["selection"])} if isinstance(payload.get("selection"), dict) else {}),
            # 0.4.5 adds policy diagnostics (rerank_mode, floor, k_sent, step3_calls, prompt_chars, policy ...): keep every extra top-level key
            "diag": {k: v for k, v in payload.items() if k not in ("answer", "hits", "error", "selection", "query", "targets_searched", "notes")}}


def summarize_selection(sel: dict) -> dict:
    """0.4.4 Step-0 diagnostics kept per run: fallback (+reason), floor, reranker decision, timings, and whether vectors were used."""
    cands = sel.get("candidates") or []
    return {"fallback": sel.get("fallback"), "fallback_reason": sel.get("fallback_reason"), "floor_fired": sel.get("floor_fired"),
            "rerank": sel.get("rerank"), "timings_ms": sel.get("timings_ms"), "unreadable": sel.get("unreadable"),
            "rerank_mode": sel.get("rerank_mode"), "floor": sel.get("floor"), "k_sent": sel.get("k_sent"), "step3_calls": sel.get("step3_calls"),
            "prompt_chars": sel.get("prompt_chars"), "policy": sel.get("policy"), "top_scores": sel.get("top_scores"),
            "n_candidates": len(cands), "dense_candidates": sum(1 for c in cands if c.get("dense_rank") is not None),
            "reranked": sum(1 for c in cands if c.get("rerank") is not None), "candidates": cands}


async def run_unit(ctx: dict, questions: list[dict], run_idx: int, out: Path, retries: int = 2, phase: str | None = None) -> dict:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from mcp.types import Implementation

    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["qid"] for l in out.open()} if out.exists() else set()
    todo = [q for q in questions if q["id"] not in done]
    stats = {"unit": ctx["id"], "asked": 0, "failed": 0, "skipped": len(done)}
    params = StdioServerParameters(command=str(ctx["bin"]), args=["mcp-server"], env=env_for(ctx), cwd=str(ctx["proj"]))
    with open(ctx["root"] / "server.log", "a") as errlog:
        async with stdio_client(params, errlog=errlog) as (r, w):
            async with ClientSession(r, w, read_timeout_seconds=timedelta(seconds=TIMEOUT_S + 30),
                                     client_info=Implementation(name="opencode", version="bench")) as s:
                await s.initialize()
                for i, q in enumerate(todo):
                    if ctx.get("s2") or i % 10 == 0:
                        check_cap(phase=phase)
                    attempts, rec = [], None
                    for a in range(retries + 1):
                        before = _rows(ctx)
                        try:
                            rec = await _call(s, q["question"])
                            err = None
                        except asyncio.TimeoutError:
                            rec, err = {"secs": TIMEOUT_S, "is_error": True, "answer": None, "hits": []}, "timeout"
                        usage = _delta(before, _rows(ctx))
                        infra = err != "timeout" and _is_infra(rec["answer"], rec["is_error"], usage, rec.get("selection"))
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
            return await run_unit(ctx, questions.get(u["id"], []), run_idx, out_dir / f"steroid_{u['id']}_r{run_idx}.jsonl", phase=run)

    return await asyncio.gather(*(one(u) for u in units))
