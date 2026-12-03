"""Step 6: scoring + statistics (pure functions, no I/O beyond reading result files).

  per_question():     collapse N runs to one score per question per arm (mean of PASS=1/FAIL=0 across runs)
  paired_bootstrap(): CI on the paired difference (Steroid - Mem0) resampling QUESTIONS (not runs)
  decide():           the pre-registered rule: WIN = CI wholly above 0 AND point diff >= 5 pts; LOSS = CI wholly below 0; else TIE
  ledger_by_tag():    OpenAI $ and tokens per tag prefix from the logging proxy's JSONL ledgers
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import numpy as np

WIN_MARGIN = 0.05


def per_question(verdicts: list[dict]) -> dict[str, float]:
    """verdicts: {qid, run, pass(bool)} -> {qid: mean over runs}."""
    acc: dict[str, list[float]] = defaultdict(list)
    for v in verdicts:
        acc[v["qid"]].append(1.0 if v["pass"] else 0.0)
    return {q: float(np.mean(x)) for q, x in acc.items()}


def accuracy(scores: dict[str, float], classes: dict[str, str] | None = None) -> dict:
    out = {"overall": float(np.mean(list(scores.values()))) if scores else float("nan"), "n": len(scores)}
    if classes:
        by: dict[str, list[float]] = defaultdict(list)
        for q, s in scores.items():
            by[classes.get(q, "?")].append(s)
        out["by_class"] = {c: {"acc": float(np.mean(v)), "n": len(v)} for c, v in sorted(by.items())}
    return out


def paired_bootstrap(a: dict[str, float], b: dict[str, float], n_boot: int = 10000, seed: int = 20261202) -> dict:
    """a, b: per-question scores for the two arms. Resamples the shared questions; 95% percentile CI on mean(a-b)."""
    qs = sorted(set(a) & set(b))
    if not qs:
        raise ValueError("no shared questions")
    d = np.array([a[q] - b[q] for q in qs])
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(d), size=(n_boot, len(d)))
    means = d[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return {"n": len(qs), "diff": float(d.mean()), "ci_lo": float(lo), "ci_hi": float(hi),
            "discordant": int((d != 0).sum())}


def decide(boot: dict, margin: float = WIN_MARGIN) -> str:
    if boot["ci_lo"] > 0 and boot["diff"] >= margin:
        return "WIN"
    if boot["ci_hi"] < 0:
        return "LOSS"
    return "TIE"


def ledger_by_tag(ledger_dir: Path, prefix: str = "") -> dict[str, dict]:
    """Sum usd + tokens per tag (only tags starting with prefix)."""
    out: dict[str, dict] = defaultdict(lambda: {"usd": 0.0, "in": 0, "out": 0, "calls": 0})
    for f in Path(ledger_dir).glob("*.jsonl"):
        for line in f.open():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            t = r.get("tag", "")
            if not t.startswith(prefix):
                continue
            u = r.get("usage") or {}
            d = out[t]
            d["usd"] += r.get("usd") or 0.0
            d["in"] += u.get("prompt_tokens", 0) or 0
            d["out"] += u.get("completion_tokens", 0) or 0
            d["calls"] += 1
    return dict(out)


def percentile(xs: list[float], p: float) -> float:
    return float(np.percentile(xs, p)) if xs else float("nan")


DATE_RE = __import__("re").compile(r"20\d\d-\d\d-\d\d")


def temporal_verdict(answer: str, span: list[str]) -> bool:
    """Date questions: correct iff the answer names at least one date and EVERY date it names lies within the evidence session's
    UTC span [start, end]. Both systems see one date per session, so a date inside the session counts as right."""
    ds = DATE_RE.findall(answer or "")
    return bool(ds) and all(span[0] <= d <= span[1] for d in ds)
