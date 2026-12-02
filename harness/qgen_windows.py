"""Step 8a: pick evidence windows for question drafting (script-side, seeded, no model).

A window = one (user prompt -> assistant response) pair from a session, with its session id / pair index / date / title.
Each window gets a TARGET class so quotas are met by construction. Unanswerable questions are drafted from a FOREIGN window
(another repo) and asked against this unit, so the correct answer is "not discussed".
Output: questions/windows/<unit>.jsonl  (consumed by the drafting agents; evidence for the review sheet)
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from . import render
from .common import CFG, ROOT

SWE = Path(CFG["paths"]["swe_chat"])
SEED = CFG["selection"]["seed"] + "-qgen"
EDIT_TOOLS = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
PATH_RE = re.compile(r'(?:"file_path"|"path"|\*\*\* (?:Update|Add|Delete) File:)\s*:?\s*"?([^"\n\\]+?)["\\\n]')
TRIVIAL = re.compile(r"^(ok|okay|thanks?|thank you|yes|yeah|continue|go|go on|do it|lgtm|sure|nice|great|done)\b[\s.!]*$", re.I)

QUOTAS = {"tool-input": 18, "decision": 14, "fact": 14, "temporal": 8, "unanswerable": 10}
REH_QUOTAS = {"reh-git-sync": {"tool-input": 8, "decision": 8, "fact": 8, "temporal": 4, "unanswerable": 4},
              "reh-agentmux": {"tool-input": 2, "decision": 3, "fact": 4, "temporal": 1, "unanswerable": 2}}


def _h(*parts) -> str:
    return hashlib.sha256((SEED + "|".join(map(str, parts))).encode()).hexdigest()


def windows_for(unit: dict) -> list[dict]:
    out = []
    for s in unit["sessions"]:
        ses = render.parse(SWE / s["transcript_path"], s["agent"], s["created_at"])
        for i, (u, a) in enumerate(render.pairs(ses)):
            tools = [l for l in a.splitlines() if l.startswith("[tool ")]
            text = "\n".join(l for l in a.splitlines() if not l.startswith("[tool "))
            edit_paths = sorted({m.strip() for l in tools if (l.startswith("[tool " + tuple(EDIT_TOOLS)[0]) or any(l.startswith(f"[tool {t}:") for t in EDIT_TOOLS) or "apply_patch" in l or "*** Update File" in l)
                                 for m in PATH_RE.findall(l)})
            out.append({"unit": unit["id"], "session_id": s["session_id"], "pair": i, "agent": s["agent"], "date": ses["date"],
                        "title": ses["title"], "user": u[:1200], "assistant_text": text[:1800], "tool_lines": [l[:220] for l in tools[:8]],
                        "edit_paths": edit_paths[:6], "n_user": len(u), "n_text": len(text)})
    return out


def pick(unit: dict, quotas: dict[str, int], foreign: list[dict]) -> list[dict]:
    ws = [w for w in windows_for(unit) if w["n_user"] >= 20 and not TRIVIAL.match(w["user"].strip())]
    used: set[tuple] = set()
    chosen: list[dict] = []

    def take(cands: list[dict], cls: str, n: int) -> None:
        # round-robin across sessions so no single session dominates; order within a session by seeded hash
        by: dict[str, list[dict]] = {}
        for w in sorted(cands, key=lambda w: _h(w["session_id"], w["pair"], cls)):
            by.setdefault(w["session_id"], []).append(w)
        keys = sorted(by, key=lambda k: _h(k, cls))
        got = 0
        while got < n and any(by.values()):
            for k in keys:
                if got >= n:
                    break
                while by[k] and (by[k][0]["session_id"], by[k][0]["pair"]) in used:
                    by[k].pop(0)
                if by[k]:
                    w = by[k].pop(0)
                    used.add((w["session_id"], w["pair"]))
                    chosen.append({**w, "target_class": cls})
                    got += 1

    take([w for w in ws if w["edit_paths"]], "tool-input", quotas.get("tool-input", 0))
    rich = [w for w in ws if w["n_text"] >= 250 and not w["edit_paths"]] or [w for w in ws if w["n_text"] >= 250]
    for cls in ("decision", "fact", "temporal"):
        take(rich, cls, quotas.get(cls, 0))
    # unanswerable: foreign windows (other repo), asked against this unit
    fw = [w for w in foreign if w["unit"] != unit["id"] and w["n_text"] >= 250]
    got = sorted(fw, key=lambda w: _h(unit["id"], w["session_id"], w["pair"]))[: quotas.get("unanswerable", 0)]
    chosen += [{**w, "target_class": "unanswerable", "asked_against_unit": unit["id"]} for w in got]
    for i, w in enumerate(chosen):
        w["wid"] = f"{unit['id']}-w{i:03d}"
    return chosen


def main() -> None:
    m = json.loads((ROOT / "corpus" / "manifest.json").read_text())
    units = m["units"]
    all_w = {u["id"]: [w for w in windows_for(u) if w["n_user"] >= 20] for u in units}

    def foreign_for(u: dict) -> list[dict]:
        # different REPO only (the three entireio/cli units share a codebase, so never foreign to each other)
        return [w for v in units if v["repo"] != u["repo"] and v["split"] == u["split"] for w in all_w[v["id"]]]

    d = ROOT / "questions" / "windows"
    d.mkdir(parents=True, exist_ok=True)
    for u in units:
        q = REH_QUOTAS.get(u["id"], QUOTAS)
        if u["split"] == "rehearsal":
            for v in units:   # rehearsal foreign windows may come from the other rehearsal repo or any test repo
                pass
        chosen = pick(u, q, foreign_for(u) if u["split"] == "test" else [w for v in units if v["repo"] != u["repo"] for w in all_w[v["id"]]])
        (d / f"{u['id']}.jsonl").write_text("\n".join(json.dumps(w, ensure_ascii=False) for w in chosen))
        by = {}
        for w in chosen:
            by[w["target_class"]] = by.get(w["target_class"], 0) + 1
        print(f"{u['id']:18} {len(chosen):3} windows {by}")


if __name__ == "__main__":
    main()
