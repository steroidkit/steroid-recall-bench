"""APFS-clone the study-2 sandboxes for a dev check, so the frozen ones are never touched (no model calls).

  python3 tools/s2_clone.py <clone-name> --proxy-tag <tag> [--proxy-port 8899] [--units a,b]

For every unit: `cp -c -R sbx/s2/<unit> sbx/<clone-name>/<unit>` (copy-on-write), then in the clone
  - delete OpenCode's database and logs (so the cost ledger counts only this run, and nothing is double counted),
  - rewrite `.config/opencode/opencode.json` so OpenAI traffic goes through the logging proxy at http://127.0.0.1:<port>/t/<tag>/v1
    (every request is logged with its tokens, including OpenCode's hidden title request),
  - keep READY (the readiness gate already passed for the source).
Use with  BENCH_SBX_CLONE=<clone-name>  (harness.steroid_run then puts HOME in the clone and keeps the original project path).
The clone name must start with "s2" so the study-2 spend accounting and cap include it.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from harness.common import DATA  # noqa: E402


def clone_unit(unit: str, name: str, tag: str, port: int) -> dict:
    src, dst = DATA / "sbx" / "s2" / unit, DATA / "sbx" / name / unit
    if not (src / "READY").exists():
        raise SystemExit(f"{src} is not READY (run tools/s2_prepare.py first)")
    if dst.exists():
        raise SystemExit(f"{dst} exists; choose a new clone name or delete it")
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["cp", "-c", "-R", str(src), str(dst)], check=True)       # -c: clonefile (copy-on-write)
    oc = dst / "home" / ".local" / "share" / "opencode"
    if oc.exists():
        shutil.rmtree(oc)
    cfg_path = dst / "home" / ".config" / "opencode" / "opencode.json"
    cfg = json.loads(cfg_path.read_text())
    cfg.setdefault("provider", {}).setdefault("openai", {})["options"] = {"baseURL": f"http://127.0.0.1:{port}/t/{tag}/v1"}
    cfg_path.write_text(json.dumps(cfg))
    return {"unit": unit, "dst": str(dst), "opencode_cfg": cfg["provider"]["openai"]["options"]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--proxy-tag", required=True)
    ap.add_argument("--proxy-port", type=int, default=8899)
    ap.add_argument("--units", default="")
    a = ap.parse_args()
    if not a.name.startswith("s2") or a.name == "s2":
        sys.exit("clone name must start with s2 and differ from s2 itself")
    units = a.units.split(",") if a.units else [d.name for d in sorted((DATA / "sbx" / "s2").iterdir()) if (d / "READY").exists()]
    for u in units:
        print(clone_unit(u, a.name, a.proxy_tag, a.proxy_port))
