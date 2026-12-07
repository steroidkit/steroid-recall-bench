"""Study 2, Step A: build the 0.4.4 sandboxes (sbx/s2/<unit>) for the 8 test units + 2 rehearsal units, then verify
(1) every placed transcript is byte-identical to study 1's (sbx/test or sbx/d1) apart from the sandbox path, with the same mtime;
(2) the readiness gate (same sessions, dates and turn counts as study 1's verified index; keyword rows; vectors 100%).
No model calls. Writes results/s2_prep.json.

  python -m tools.s2_prepare [--conc 3] [--units a,b]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from harness import steroid_run
from harness.common import DATA, ROOT

STORES = (".claude/projects", ".codex/sessions", ".cursor/projects")


def placed_files(home: Path) -> dict[str, Path]:
    out = {}
    for store in STORES:
        base = home / store
        if base.exists():
            for f in base.rglob("*.jsonl"):
                out[str(f.relative_to(home))] = f
    return out


def norm(text: bytes, root: Path) -> bytes:
    return text.replace(str(root).encode(), b"<SBX>")


def compare_with_study1(unit_id: str) -> dict:
    new_root = DATA / "sbx" / "s2" / unit_id
    for phase in ("test", "d1"):
        old_root = DATA / "sbx" / phase / unit_id
        if (old_root / "home").exists():
            break
    else:   # study 1's sandboxes are not on this machine: nothing to compare against (the manifest's sha256s were checked at download)
        return {"study1_sandbox": None, "files": len(placed_files(new_root / "home")), "identical": None, "skipped": "no study-1 sandboxes here"}
    new, old = placed_files(new_root / "home"), placed_files(old_root / "home")
    # file names embed the sanitised sandbox path for Claude Code / Cursor: compare on the normalised relative path
    key = lambda rel, root: rel.replace(str(root).replace("/", "-"), "<SBX>").replace(str(root).lstrip("/").replace("/", "-"), "<SBX>")
    nk = {key(r, new_root): p for r, p in new.items()}
    ok_ = {key(r, old_root): p for r, p in old.items()}
    diff_bytes, diff_mtime = [], []
    for k in sorted(set(nk) & set(ok_)):
        a, b = nk[k], ok_[k]
        if hashlib.sha256(norm(a.read_bytes(), new_root)).digest() != hashlib.sha256(norm(b.read_bytes(), old_root)).digest():
            diff_bytes.append(k)
        if int(os.stat(a).st_mtime) != int(os.stat(b).st_mtime):
            diff_mtime.append(k)
    return {"study1_sandbox": phase, "files": len(nk), "missing": sorted(set(ok_) - set(nk)), "extra": sorted(set(nk) - set(ok_)),
            "bytes_differ": diff_bytes, "mtime_differs": diff_mtime,
            "identical": not (set(ok_) ^ set(nk)) and not diff_bytes and not diff_mtime}


def one(unit: dict) -> dict:
    try:
        ctx = steroid_run.prepare(unit, "s2prep")
        ready = json.loads((ctx["root"] / "READY").read_text())
        err = None
    except Exception as exc:  # report, never hide
        ready, err = None, str(exc)[:800]
    cmp_ = compare_with_study1(unit["id"])
    ms = [p for p in (DATA / "sbx" / "s2" / unit["id"] / "home").rglob("*") if "onnxruntime" in str(p).lower() or "microsoft" in str(p).lower()]
    return {"unit": unit["id"], "ready": ready, "error": err, "transcripts": cmp_, "onnx_telemetry_paths": [str(p) for p in ms]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--conc", type=int, default=3)
    ap.add_argument("--units", default="")
    a = ap.parse_args()
    m = json.loads((ROOT / "corpus" / "manifest.json").read_text())
    units = [u for u in m["units"] if u["split"] in ("test", "rehearsal")]
    if a.units:
        units = [u for u in units if u["id"] in a.units.split(",")]
    with ThreadPoolExecutor(a.conc) as ex:
        res = list(ex.map(one, units))
    out = ROOT / "results" / "s2_prep.json"
    out.parent.mkdir(exist_ok=True)
    prev = json.loads(out.read_text()) if out.exists() else {}
    prev.update({r["unit"]: r for r in res})
    out.write_text(json.dumps(prev, indent=1))
    for r in res:
        t = r["transcripts"]
        print(r["unit"], "READY" if r["ready"] and r["ready"].get("ok") else f"NOT READY: {r['error']}",
              f"| transcripts {t['files']} identical={t['identical']}", f"| onnx paths {len(r['onnx_telemetry_paths'])}", flush=True)
