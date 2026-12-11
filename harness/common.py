"""Shared config + spend ledger.

The ledger sums every OpenAI cost source we have:
  * `<data_root>/ledgers/*.jsonl`  (the logging proxy: one line per Mem0-side call, with `usd`)
  * OpenCode session databases under `<data_root>/sbx/*/home/.local/share/opencode/opencode*.db`
    (`session_v2.cost`, which OpenCode computes from the pinned gpt-4o prices)
  * hand-entered Phase 0 rows in `<data_root>/spend-ledger.csv` (kept for history)
`check_cap()` raises when the total passes the hard cap so every runner can stop itself.
"""
from __future__ import annotations

import glob
import json
import os
import sqlite3
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CFG = yaml.safe_load((ROOT / "configs" / "bench.yaml").read_text())

# Environment overrides, so the harness runs on any machine without editing the pinned config (see README "Environment variables").
# Data paths follow BENCH_DATA_ROOT when it is set (or when the configured path does not exist on this machine).
ENV_PATHS = {   # env var -> (config section, key, default relative to the data root or None)
    "BENCH_SWE_CHAT": ("paths", "swe_chat", "swe-chat/202b071f"),
    "BENCH_MEM0_HARNESS": ("paths", "mem0_harness", "third_party/memory-benchmarks"),
    "BENCH_OPENCODE": ("paths", "opencode", None),
    "BENCH_OPENAI_KEY_FILE": ("paths", "openai_key_file", None),
    "BENCH_HF_TOKEN_FILE": ("paths", "hf_token_file", None),
    "BENCH_STEROID_BIN": ("study2", "steroid_bin", None),
    "BENCH_MODEL_PACK": ("study2", "model_pack", None),
}


def _apply_env(cfg: dict) -> Path:
    data = Path(os.environ.get("BENCH_DATA_ROOT") or cfg["paths"]["data_root"]).expanduser()
    if "BENCH_DATA_ROOT" not in os.environ and not data.exists():
        data = ROOT.parent / "steroid-recall-bench-data"   # sibling folder by convention
    cfg["paths"]["data_root"] = str(data)
    for var, (sec, key, rel) in ENV_PATHS.items():
        if os.environ.get(var):
            cfg[sec][key] = os.path.expanduser(os.environ[var])
        elif rel and ("BENCH_DATA_ROOT" in os.environ or not Path(cfg[sec][key]).expanduser().exists()):
            cfg[sec][key] = str(data / rel)
    if os.environ.get("BENCH_OPENCODE"):
        cfg["study2"]["opencode"] = cfg["paths"]["opencode"]   # one caller for every phase
    elif not Path(cfg["study2"]["opencode"]).exists():
        cfg["study2"]["opencode"] = cfg["paths"]["opencode"]
    if os.environ.get("BENCH_RERANK"):
        cfg["study2"]["rerank"] = os.environ["BENCH_RERANK"]
    if os.environ.get("BENCH_CAP_USD"):
        cfg["study2"]["hard_cap"] = float(os.environ["BENCH_CAP_USD"])
    return data


DATA = _apply_env(CFG)


def openai_key() -> str:
    """OPENAI_API_KEY if set, else the key file (never printed, never written to results)."""
    if os.environ.get("OPENAI_API_KEY"):
        return os.environ["OPENAI_API_KEY"].strip()
    return Path(CFG["paths"]["openai_key_file"]).expanduser().read_text().strip()


def proxy_spend() -> dict[str, float]:
    out: dict[str, float] = {}
    for f in glob.glob(str(DATA / "ledgers" / "*.jsonl")):
        tag = Path(f).stem
        for line in open(f):
            try:
                out[tag] = out.get(tag, 0.0) + (json.loads(line).get("usd") or 0.0)
            except ValueError:
                continue
    return out


def opencode_spend() -> dict[str, float]:
    """OpenCode's own recorded cost (session_v2.cost) per sandbox. Layouts: sbx/<phase>/<unit>/home (harness) and sbx/<name>/home (phase 0)."""
    out: dict[str, float] = {}
    pats = ["/sbx/*/*/home/.local/share/opencode/opencode*.db", "/sbx/*/home/.local/share/opencode/opencode*.db"]
    for pat in pats:
        for db in glob.glob(str(DATA) + pat):
            try:
                con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
                key = db.split("/sbx/")[1].split("/home/")[0]
                out[key] = float(con.execute("select coalesce(sum(cost),0) from session_v2").fetchone()[0])
                con.close()
            except sqlite3.Error:
                continue
    return out


def phase0_manual() -> float:
    """Phase 0 rows already measured by hand (their sandboxes/proxy ledgers may not exist any more)."""
    # Phase 0 steroid-side rows up to the C3 re-run (0.2443) + D0 attempts 1-2 whose sandbox was deleted for the mtime fix (~0.15, estimated)
    return 0.3943


def total() -> dict:
    p, o = proxy_spend(), opencode_spend()
    # NOTE: the Phase 0 'c3' sandbox DB is already counted inside phase0_manual(); skip it to avoid double count
    o_counted = {k: v for k, v in o.items() if k != "c3"}
    t = round(sum(p.values()) + sum(o_counted.values()) + phase0_manual(), 4)
    return {"total_usd": t, "proxy": {k: round(v, 4) for k, v in p.items()},
            "opencode": {k: round(v, 4) for k, v in o_counted.items()}, "phase0_manual": phase0_manual()}


def is_study2(phase: str | None) -> bool:
    return bool(phase) and phase.startswith(CFG["study2"]["phase_prefix"])


def study2_total() -> float:
    """Study-2 spend only: proxy ledgers named <prefix>*.jsonl + OpenCode sandboxes under sbx/<prefix>*/."""
    pre = CFG["study2"]["phase_prefix"]
    p = sum(v for k, v in proxy_spend().items() if k.startswith(pre))
    # OpenCode's own database is the cost source for Steroid's answers (its requests may reach OpenAI over a websocket, which the proxy
    # logs without usage), the proxy ledger for judge calls. Any request seen by both is counted twice: conservative for a spend cap.
    o = sum(v for k, v in opencode_spend().items() if k.startswith(pre))
    return round(p + o, 4)


def check_cap(extra: float = 0.0, phase: str | None = None) -> float:
    if is_study2(phase):
        t, cap, what = study2_total(), CFG["study2"]["hard_cap"], "study-2"
    else:
        t, cap, what = total()["total_usd"], CFG["budget_usd"]["hard_cap"], "study-1"
    if t + extra >= cap:
        raise RuntimeError(f"{what} spend ${t:.2f} (+${extra:.2f} planned) reached the ${cap} hard cap: STOP and report")
    return t


if __name__ == "__main__":
    print(json.dumps(total(), indent=1))
    print("cap:", CFG["budget_usd"]["hard_cap"])
    print("study-2 spend:", study2_total(), "of cap", CFG["study2"]["hard_cap"])
