"""Step 3: normaliser.

One canonical form per session (user text, assistant text, tool INPUTS; no tool results, no reasoning), parsed from the
three native formats in SWE-chat (Claude Code JSONL, Codex rollout JSONL, Cursor CLI agent-transcript JSONL), and:

  * `mem0_pairs()`  : (user, assistant) message pairs with a "[session title · agent · date]" header, for Mem0 (Option A)
  * `place_native()`: copies the RAW transcripts into a sandbox HOME in each agent's native store (project path rewritten),
                      so Steroid's own readers index them exactly as they would on a real machine.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from .common import CFG

SWE = Path(CFG["paths"]["swe_chat"])
MAX_CHARS = CFG["mem0"]["max_chars_per_message"]
TOOL_CHARS = 600
SOURCE = {"Claude Code": "claude-code", "Codex": "codex", "Cursor": "cursor-cli"}
SKIP_PREFIX = ("<command-name>", "<command-message>", "<command-args>", "<local-command", "<system-reminder>",
               "Caveat:", "[Request interrupted", "# AGENTS.md instructions", "<environment_context>",
               "<INSTRUCTIONS>", "<user_instructions>", "<turn_aborted>", "<ide_",
               # synthetic "user" turns injected by agent runtimes (not typed by the developer)
               "<task-notification>", "<teammate-message", "<subagent_notification>", "This session is being continued",
               "<bash-input>", "<bash-stdout>", "<bash-stderr>", "<skill>", "<codex_internal_context", "[entire]")


def _skip(text: str) -> bool:
    return text.lstrip().startswith(SKIP_PREFIX)


def _blocks(content) -> tuple[str, list[dict]]:
    """-> (text, tool_inputs). tool_result blocks (with or without a `type` key) are dropped."""
    if isinstance(content, str):
        return content, []
    texts, tools = [], []
    for b in content or []:
        if not isinstance(b, dict):
            continue
        t = b.get("type")
        if "tool_use_id" in b or t == "tool_result":
            continue
        if t in ("text", "input_text", "output_text"):
            texts.append(b.get("text", ""))
        elif t == "tool_use":
            tools.append({"name": b.get("name"), "input": b.get("input")})
    return "\n".join(x for x in texts if x), tools


def _turns_claude(lines) -> tuple[list[dict], str | None]:
    turns, title = [], None
    for o in lines:
        ty = o.get("type")
        if ty == "ai-title":
            title = o.get("aiTitle") or o.get("title") or title
        if ty not in ("user", "assistant") or o.get("isSidechain") or o.get("isMeta") or "message" not in o:
            continue
        m = o["message"]
        text, tools = _blocks(m.get("content"))
        if ty == "user" and (not text.strip() or _skip(text)):
            continue
        if text.strip() or tools:
            turns.append({"role": ty, "text": text, "tools": tools, "ts": o.get("timestamp", "")})
    return turns, title


def _turns_codex(lines) -> tuple[list[dict], str | None]:
    turns = []
    for o in lines:
        if o.get("type") != "response_item":
            continue
        p = o.get("payload", {})
        ts = o.get("timestamp", "")
        if p.get("type") == "message" and p.get("role") in ("user", "assistant"):
            text, _ = _blocks(p.get("content"))
            if p["role"] == "user" and (not text.strip() or _skip(text)):
                continue
            if text.strip():
                turns.append({"role": p["role"], "text": text, "tools": [], "ts": ts})
        elif p.get("type") in ("function_call", "custom_tool_call"):
            args = p.get("arguments", p.get("input"))
            turns.append({"role": "assistant", "text": "", "tools": [{"name": p.get("name"), "input": args}], "ts": ts})
    return turns, None


def _turns_cursor(lines) -> tuple[list[dict], str | None]:
    turns = []
    for o in lines:
        role = o.get("role")
        m = o.get("message") or {}
        text, tools = _blocks(m.get("content") if isinstance(m, dict) else m)
        if role == "user":
            mm = re.search(r"<user_query>(.*?)</user_query>", text, re.S)
            text = mm.group(1).strip() if mm else text
            if not text.strip() or _skip(text):
                continue
        if role in ("user", "assistant") and (text.strip() or tools):
            turns.append({"role": role, "text": text, "tools": tools, "ts": ""})
    return turns, None


PARSERS = {"Claude Code": _turns_claude, "Codex": _turns_codex, "Cursor": _turns_cursor}


def _utc(stamp: str) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(stamp).strip().replace("Z", "+00:00").replace(" ", "T", 1))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.astimezone(timezone.utc)


def record_times(lines: list[dict], fallback: str = "") -> list[datetime]:
    """UTC times of TOP-LEVEL records only (never timestamps quoted inside message text or tool output). Formats without per-record
    times (Cursor CLI) fall back to the dataset's created_at, converted to UTC."""
    ts = [d for d in (_utc(o["timestamp"]) for o in lines if isinstance(o, dict) and isinstance(o.get("timestamp"), str)) if d]
    if not ts and fallback:
        d = _utc(fallback)
        ts = [d] if d else []
    return sorted(ts)


def parse(path: Path, agent: str, fallback_date: str = "") -> dict:
    lines = []
    for ln in path.open(encoding="utf-8", errors="replace"):
        try:
            lines.append(json.loads(ln))
        except ValueError:
            continue
    turns, title = PARSERS[agent](lines)
    first_user = next((t["text"] for t in turns if t["role"] == "user"), "")
    rt = record_times(lines, fallback_date)
    date = rt[0].date().isoformat() if rt else fallback_date[:10]
    last = rt[-1].date().isoformat() if rt else date
    for t in turns:   # normalise per-turn stamps to UTC dates for gold/turn-date use
        d = _utc(t["ts"]) if t["ts"] else None
        t["ts"] = d.isoformat() if d else t["ts"]
    return {"agent": agent, "source": SOURCE[agent], "date": date, "last_date": last, "span": [date, last],
            "title": (title or " ".join(first_user.split())[:50] or "untitled").strip(), "turns": turns}


def _tool_line(t: dict) -> str:
    inp = t["input"] if isinstance(t["input"], str) else json.dumps(t["input"], ensure_ascii=False)
    return f"[tool {t['name']}: {inp[:TOOL_CHARS]}]"


def pairs(session: dict) -> list[tuple[str, str]]:
    """(user text, assistant text + tool inputs) per user prompt, in order."""
    out, cur_u, cur_a = [], None, []
    for t in session["turns"]:
        if t["role"] == "user":
            if cur_u is not None:
                out.append((cur_u, "\n".join(cur_a)))
            cur_u, cur_a = t["text"], []
        elif cur_u is not None:
            if t["text"].strip():
                cur_a.append(t["text"])
            cur_a += [_tool_line(x) for x in t["tools"]]
    if cur_u is not None:
        out.append((cur_u, "\n".join(cur_a)))
    return out


def header(session: dict) -> str:
    # one date per session, the SAME one Steroid shows (last activity, UTC), so both systems get identical date information
    return f'(Session "{session["title"]}" · {session["source"]} · {session.get("last_date") or session["date"]})'


def mem0_pairs(session: dict) -> list[list[dict]]:
    h = header(session)
    return [[{"role": "user", "content": (h + "\n" + u)[:MAX_CHARS]},
             {"role": "assistant", "content": (a or "(tool work only)")[:MAX_CHARS]}] for u, a in pairs(session)]


# ---------------------------------------------------------------- native placement for Steroid
def _sanitize(p: str) -> str:
    return re.sub(r"[^A-Za-z0-9]", "-", p)


def _rewrite(text: str, proj: str) -> str:
    cwds = set(re.findall(r'"cwd":\s*"([^"]{4,})"', text))
    for c in sorted(cwds, key=len, reverse=True):
        text = text.replace(c, proj)
    return text


def _session_epoch(raw: str, fallback: str) -> float:
    """Steroid dates a session by its file's mtime, so mtime must be the session's real last-activity time: the latest TOP-LEVEL
    record timestamp (UTC), else the dataset's created_at - never a timestamp quoted inside text, never the copy time."""
    lines = []
    for ln in raw.splitlines():
        try:
            lines.append(json.loads(ln))
        except ValueError:
            continue
    rt = record_times(lines, fallback)
    return rt[-1].timestamp()


def place_native(unit: dict, home: Path) -> Path:
    """Write the unit's raw transcripts into *home*'s native stores. Returns the (git-initialised) project path."""
    proj = home / "proj" / unit["id"]
    proj.mkdir(parents=True, exist_ok=True)
    if not (proj / ".git").exists():
        subprocess.run(["git", "init", "-q", str(proj)], check=True)
    for s in unit["sessions"]:
        raw = _rewrite((SWE / s["transcript_path"]).read_text(encoding="utf-8", errors="replace"), str(proj))
        sid = s["session_id"]
        if s["agent"] == "Claude Code":
            dest = home / ".claude" / "projects" / _sanitize(str(proj)) / f"{sid}.jsonl"
        elif s["agent"] == "Codex":
            ts = (s["created_at"] or "2026-01-01T00:00:00")[:19].replace(" ", "T").replace(":", "-")
            y, m, d = ts[:10].split("-")
            dest = home / ".codex" / "sessions" / y / m / d / f"rollout-{ts}-{sid}.jsonl"
        else:  # Cursor CLI
            dest = home / ".cursor" / "projects" / _sanitize(str(proj).lstrip("/")) / "agent-transcripts" / sid / f"{sid}.jsonl"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(raw, encoding="utf-8")
        ts = _session_epoch(raw, s["created_at"])
        os.utime(dest, (ts, ts))
    return proj
