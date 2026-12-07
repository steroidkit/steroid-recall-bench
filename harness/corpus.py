"""Step 2: deterministic corpus selector.

For each unit (repo x optional contributor) pick <= max_sessions eligible sessions, stratified by agent, ordered by
sha256(seed + session_id) so the choice is reproducible and not hand-picked. Downloads only those raw transcripts from
the pinned SWE-chat revision and writes corpus/manifest.json (with per-file sha256 and a manifest hash).

  python -m harness.corpus select     # write the manifest (no download)
  python -m harness.corpus download   # fetch the transcripts listed in the manifest, record sha256
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb
import requests

from .common import CFG, ROOT

SWE = Path(CFG["paths"]["swe_chat"])
SEL = CFG["selection"]
MANIFEST = ROOT / "corpus" / "manifest.json"
HF_BASE = "https://huggingface.co/datasets/SALT-NLP/SWE-chat/resolve/" + CFG["pins"]["swe_chat_revision"] + "/"


def _rank(session_id: str) -> str:
    return hashlib.sha256((SEL["seed"] + session_id).encode()).hexdigest()


def eligible(repo: str, user: str | None) -> list[dict]:
    agents = ",".join("'" + a + "'" for a in SEL["agents"])
    w = f"and user_id like '{user}%'" if user else ""
    rows = duckdb.sql(f"""select session_id, agent, transcript_path, created_at::varchar, prompt_count, turn_count, nullif(user_id,'')
        from '{SWE}/sessions.parquet'
        where repo_id='{repo}' {w} and transcript_path<>'' and prompt_count>={SEL['min_prompts']}
          and coalesce(kind,'')='' and agent in ({agents})""").fetchall()
    return [dict(session_id=r[0], agent=r[1], transcript_path=r[2], created_at=r[3], prompt_count=r[4],
                 turn_count=int(r[5] or 0), user=r[6]) for r in rows]


def quotas(counts: dict[str, int], total: int, min_per_agent: int) -> dict[str, int]:
    """Proportional by agent, but every agent present keeps at least min_per_agent (or all it has)."""
    n = sum(counts.values())
    if n <= total:
        return dict(counts)
    q = {a: min(c, max(min_per_agent, round(total * c / n))) for a, c in counts.items()}
    while sum(q.values()) > total:  # trim the largest agent above its floor
        a = max((a for a in q if q[a] > min(counts[a], min_per_agent)), key=lambda a: q[a])
        q[a] -= 1
    return q


def select_unit(unit: dict, total: int) -> list[dict]:
    el = eligible(unit["repo"], unit.get("user"))
    by: dict[str, list[dict]] = {}
    for s in el:
        by.setdefault(s["agent"], []).append(s)
    q = quotas({a: len(v) for a, v in by.items()}, total, SEL["min_per_agent"])
    picked = []
    for a, v in by.items():
        picked += sorted(v, key=lambda s: _rank(s["session_id"]))[: q[a]]
    return sorted(picked, key=lambda s: s["created_at"])


def build_manifest() -> dict:
    units = []
    for kind, key in (("test", "test_units"), ("rehearsal", "rehearsal_units")):
        for u in CFG[key]:
            total = u.get("max_sessions", SEL["max_sessions_per_unit"])
            sess = select_unit(u, total)
            units.append({"id": u["id"], "split": kind, "repo": u["repo"], "user": u.get("user"),
                          "eligible": len(eligible(u["repo"], u.get("user"))), "sessions": sess})
    m = {"swe_chat_revision": CFG["pins"]["swe_chat_revision"], "seed": SEL["seed"], "units": units}
    m["manifest_hash"] = hashlib.sha256(json.dumps(units, sort_keys=True).encode()).hexdigest()
    return m


def local_path(s: dict) -> Path:
    return SWE / s["transcript_path"]


def _fetch(s: dict, token: str) -> None:
    p = local_path(s)
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        r = requests.get(HF_BASE + s["transcript_path"], headers={"Authorization": f"Bearer {token}"}, timeout=300)
        r.raise_for_status()
        p.write_bytes(r.content)
    b = p.read_bytes()
    s["sha256"], s["bytes"] = hashlib.sha256(b).hexdigest(), len(b)


def download(m: dict) -> None:
    token = os.environ.get("HF_TOKEN") or Path(CFG["paths"]["hf_token_file"]).expanduser().read_text().strip()
    allsess = [s for u in m["units"] for s in u["sessions"]]
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda s: _fetch(s, token), allsess))
    m["manifest_hash"] = hashlib.sha256(json.dumps(m["units"], sort_keys=True).encode()).hexdigest()


def summary(m: dict) -> str:
    lines = []
    for u in m["units"]:
        c: dict[str, int] = {}
        for s in u["sessions"]:
            c[s["agent"]] = c.get(s["agent"], 0) + 1
        mb = sum(s.get("bytes", 0) for s in u["sessions"]) / 1e6
        lines.append(f"{u['split']:9} {u['id']:18} {len(u['sessions']):3}/{u['eligible']:3} {c} {mb:.0f} MB")
    return "\n".join(lines)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "select"
    if cmd == "select":
        m = build_manifest()
    else:
        m = json.loads(MANIFEST.read_text())
        download(m)
    MANIFEST.write_text(json.dumps(m, indent=1))
    print(summary(m))
    print("manifest_hash", m["manifest_hash"])
