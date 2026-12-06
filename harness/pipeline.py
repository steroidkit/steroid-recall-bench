"""Orchestrator: run both arms on a question set, judge identically, write a report with a full-scale cost projection.

  python -m harness.pipeline run --phase d0 --units questions/d0_unit.json --questions questions/d0_questions.jsonl [--runs 1]
  python -m harness.pipeline run --phase d1 --split rehearsal --questions questions/rehearsal.jsonl

Requires: logging proxy on :8899 (ledger ledgers/<phase>.jsonl) and the Mem0 stack on :8890 (see KICKOFF-PLAN / phase0).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import urllib.error
import urllib.request
from pathlib import Path

from . import mem0_run, steroid_run
from .common import CFG, DATA, ROOT, study2_total, total
from .judge import judge_many
from .stats import accuracy, ledger_by_tag, per_question, percentile, temporal_verdict

def _test_adds() -> int:
    """Adds for a full test ingest, from the normaliser (recomputed so the projection never uses a stale constant)."""
    from . import render
    m = json.loads((ROOT / "corpus" / "manifest.json").read_text())
    return sum(len(render.mem0_pairs(render.parse(Path(CFG["paths"]["swe_chat"]) / s["transcript_path"], s["agent"], s["created_at"])))
               for u in m["units"] if u["split"] == "test" for s in u["sessions"])


TEST_ADDS = None  # filled lazily in write_report


def _jl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.open()] if p.exists() else []


def load_units(args) -> list[dict]:
    if args.units:
        u = json.loads(Path(args.units).read_text())
        return u if isinstance(u, list) else [u]
    m = json.loads((ROOT / "corpus" / "manifest.json").read_text())
    return [u for u in m["units"] if u["split"] == args.split]


def check_services(arms: tuple[str, ...] = ("steroid", "mem0"), judge: bool = True) -> None:
    # the proxy carries Mem0's and the judge's calls; Steroid's go through OpenCode (costed from its own DB)
    proxy = [("logging proxy", "http://127.0.0.1:8899/")] if (judge or "mem0" in arms) else []
    need = proxy + ([("mem0", CFG["mem0"]["host"] + "/health")] if "mem0" in arms else [])
    for name, url in need:
        try:
            urllib.request.urlopen(url, timeout=5)
        except urllib.error.HTTPError:
            pass  # the proxy answers 401/404 without a key: it is up
        except Exception as exc:
            sys.exit(f"{name} not reachable at {url}: {exc}")


async def run(args) -> None:
    arms = tuple(a.strip() for a in getattr(args, "arms", "steroid,mem0").split(",") if a.strip())
    check_services(arms, judge=not getattr(args, "no_judge", False))
    units = load_units(args)
    qs = [json.loads(l) for l in Path(args.questions).open() if l.strip()]
    by_unit: dict[str, list[dict]] = {}
    for q in qs:
        by_unit.setdefault(q["unit"], []).append(q)
    loaded = {u["id"] for u in units}
    stray = sorted({q["unit"] for q in qs} - loaded)
    if stray or not qs:   # never run (or ingest) anything when questions and units do not line up
        sys.exit(f"questions belong to units that are not loaded ({stray[:5]}); check --split / --units")
    out = ROOT / "results" / args.phase
    out.mkdir(parents=True, exist_ok=True)
    (out / "run_meta.json").write_text(json.dumps({"phase": args.phase, "units": [u["id"] for u in units], "n_questions": len(qs),
                                                   "runs": args.runs, "manifest_hash": json.loads((ROOT / "corpus/manifest.json").read_text())["manifest_hash"]}))
    sem = asyncio.Semaphore(args.conc)

    store = ROOT / "results" / "mem0_store"   # ONE Mem0 store for all phases: ingest is resumable and never repeated
    store.mkdir(parents=True, exist_ok=True)

    async def ingest(u):
        async with sem:
            return await mem0_run.ingest_unit(u, store / f"ingest_{u['id']}.jsonl")

    if "mem0" in arms:
        print("mem0 ingest:", await asyncio.gather(*(ingest(u) for u in units)), flush=True)
    for r in range(args.runs):
        # arms run ONE AFTER THE OTHER so neither is slowed or rate-limited by the other's traffic
        st = await steroid_run.run_many(units, by_unit, args.phase, r, out, conc=args.steroid_conc) if "steroid" in arms else []
        msem = asyncio.Semaphore(args.conc)

        async def ask(u):
            async with msem:
                return await mem0_run.ask_unit(u["id"], by_unit.get(u["id"], []), r, out / f"mem0_{u['id']}_r{r}.jsonl")

        mm = await asyncio.gather(*(ask(u) for u in units)) if "mem0" in arms else []
        print(f"run {r}: steroid", st, "\n        mem0", mm, flush=True)
    if getattr(args, "no_judge", False):   # study 2: all answer sets are judged together later (harness.s2_judge)
        print("answers written; judging deferred (--no-judge)", flush=True)
        return
    items = collect_items(out, {q["id"]: q for q in qs})
    rule_judge_temporal(items, out / "judge.jsonl")
    await judge_many([i for i in items if i["answer"] and not i.get("span")], out / "judge.jsonl", args.phase)
    write_report(args.phase, qs, arms)


def collect_items(out: Path, qmap: dict) -> list[dict]:
    items = []
    for arm in ("steroid", "mem0"):
        for f in out.glob(f"{arm}_*_r*.jsonl"):
            if "ingest" in f.name:
                continue
            for row in _jl(f):
                if row["qid"] not in qmap:   # answer from another batch of the same phase; judged in its own batch run
                    continue
                q = qmap[row["qid"]]
                items.append({"key": f"{arm}:{row['unit']}:{row['qid']}:r{row['run']}", "qtype": q["class"], "question": q["question"],
                              "gold": q["gold"], "answer": None if row["failed"] else row["answer"],
                              "span": (q.get("evidence") or {}).get("session_span") if q["class"] == "temporal" else None})
    return items


def rule_judge_temporal(items: list[dict], out: Path) -> None:
    """Date questions are scored by rule (identically for both arms): every date named must lie in the evidence session's UTC span."""
    done = {r["key"] for r in _jl(out)}
    with out.open("a") as f:
        for it in items:
            if it.get("span") and it["answer"] and it["key"] not in done:
                ok = temporal_verdict(it["answer"], it["span"])
                f.write(json.dumps({"key": it["key"], "verdict": "PASS" if ok else "FAIL", "raw": "rule: date within session span"}) + "\n")


def make_batches(path: Path, k: int) -> None:
    """Round-robin over a seeded order so every batch mixes units and classes (batches exist only for spend checks)."""
    import hashlib
    qs = [json.loads(l) for l in path.open() if l.strip()]
    qs.sort(key=lambda q: hashlib.sha256((CFG["selection"]["seed"] + "|batch|" + q["id"]).encode()).hexdigest())
    for i in range(k):
        part = qs[i::k]
        (path.parent / f"{path.stem}_batch_{i + 1}.jsonl").write_text("\n".join(json.dumps(q, ensure_ascii=False) for q in part))
        print(f"batch {i + 1}: {len(part)} questions")


def write_report(phase: str, qs: list[dict], arms: tuple[str, ...] = ("steroid", "mem0")) -> None:
    out = ROOT / "results" / phase
    qmap = {q["id"]: q for q in qs}
    verd = {r["key"]: r["verdict"] == "PASS" for r in _jl(out / "judge.jsonl")}
    rows = {a: [] for a in ("steroid", "mem0") if a in arms}
    for arm in rows:
        for f in out.glob(f"{arm}_*_r*.jsonl"):
            if "ingest" not in f.name:
                rows[arm] += [r for r in _jl(f) if r["qid"] in qmap]   # report only the questions asked for
    led = ledger_by_tag(DATA / "ledgers")
    L = [f"# Report: phase `{phase}`", ""]
    summ = {}
    for arm in rows:
        vs, fails = [], 0
        for r in rows[arm]:
            k = f"{arm}:{r['unit']}:{r['qid']}:r{r['run']}"
            if r["failed"]:
                fails += 1
                vs.append({"qid": r["qid"], "run": r["run"], "pass": False})  # timeouts/failures count as wrong
            elif k in verd:
                vs.append({"qid": r["qid"], "run": r["run"], "pass": verd[k]})
        sc = per_question(vs)
        acc = accuracy(sc, {q: qmap[q]["class"] for q in sc})
        secs = [r["secs"] for r in rows[arm]]
        if arm == "steroid":
            usd = [r["usage"]["usd"] for r in rows[arm]]
            tin = [r["usage"]["in"] for r in rows[arm]]
            calls = [r["usage"]["calls"] for r in rows[arm]]
        else:
            usd, tin, calls = [], [], []
            for r in rows[arm]:
                t = led.get(f"mem0ans:{r['unit']}:{r['qid']}:r{r['run']}", {"usd": 0, "in": 0, "calls": 0})
                usd.append(t["usd"]); tin.append(t["in"]); calls.append(t["calls"])
        jusd = [led.get(f"judge:{phase}:{arm}:{r['unit']}:{r['qid']}:r{r['run']}", {"usd": 0})["usd"] for r in rows[arm]]
        summ[arm] = {"acc": acc, "fails": fails, "n": len(rows[arm]), "secs_p50": percentile(secs, 50), "secs_p95": percentile(secs, 95),
                     "usd_mean": statistics.fmean(usd) if usd else 0, "tok_in_mean": statistics.fmean(tin) if tin else 0,
                     "calls_mean": statistics.fmean(calls) if calls else 0, "judge_usd_mean": statistics.fmean(jusd) if jusd else 0}
    L += ["| arm | asked | failures | accuracy | p50 s | p95 s | answer-side $/q | input tokens/q | model calls/q | judge $/q |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for arm, s in summ.items():
        L.append(f"| {arm} | {s['n']} | {s['fails']} | {s['acc']['overall']:.2f} (n={s['acc']['n']}) | {s['secs_p50']:.0f} | {s['secs_p95']:.0f} | "
                 f"${s['usd_mean']:.4f} | {s['tok_in_mean']:.0f} | {s['calls_mean']:.1f} | ${s['judge_usd_mean']:.4f} |")
    L += ["", "## Per class", "| class | " + " | ".join(summ) + " |", "|---|" + "---|" * len(summ)]
    for c in sorted({q["class"] for q in qs}):
        cells = []
        for arm in summ:
            bc = summ[arm]["acc"].get("by_class", {}).get(c)
            cells.append(f"{bc['acc']:.2f} (n={bc['n']})" if bc else "-")
        L.append(f"| {c} | " + " | ".join(cells) + " |")
    ing = [r for f in (ROOT / "results" / "mem0_store").glob("ingest_*.jsonl") for r in _jl(f)] or \
          [r for f in out.glob("mem0_ingest_*.jsonl") for r in _jl(f)]
    ing_usd = ledger_by_tag(DATA / "ledgers", phase).get(phase, {"usd": 0})["usd"]
    per_add = ing_usd / max(1, sum(1 for r in ing if r["ok"]))
    zero = {"usd_mean": 0, "judge_usd_mean": 0}
    st_q = summ.get("steroid", zero)["usd_mean"] + summ.get("steroid", zero)["judge_usd_mean"]
    mm_q = summ.get("mem0", zero)["usd_mean"] + summ.get("mem0", zero)["judge_usd_mean"]
    global TEST_ADDS
    TEST_ADDS = TEST_ADDS or _test_adds()
    proj = {"steroid": st_q * 300 * 3, "mem0_questions": mm_q * 300 * 3, "mem0_ingest": per_add * TEST_ADDS}
    L += ["", f"Mem0 ingest this phase: {len(ing)} adds, {sum(r['memories'] for r in ing)} memories, "
              f"{sum(1 for r in ing if not r['ok'])} failed, ${ing_usd:.4f} (${per_add:.5f}/add).", "",
          "## Projection for the full test (300 questions x 3 runs, both arms) [est. from this phase's means]",
          f"- Steroid: ${proj['steroid']:.0f}  |  Mem0 questions: ${proj['mem0_questions']:.0f}  |  Mem0 ingest ({TEST_ADDS} adds): ${proj['mem0_ingest']:.0f}",
          f"- **Projected test total: ${sum(proj.values()):.0f}**  (+ dev 60q ~${(st_q + mm_q) * 60:.0f}, rehearsal, contingency)",
          f"- Spend to date (all phases): ${total()['total_usd']:.2f}; study 2: ${study2_total():.2f} of ${CFG['study2']['hard_cap']} cap", "",
          "## Per question", "| key | gold | steroid | mem0 |", "|---|---|---|---|"]
    for q in qs:
        def cell(arm):
            vs = [("FAILED-RUN" if r["failed"] else ("PASS" if verd.get(f"{arm}:{r['unit']}:{r['qid']}:r{r['run']}") else "FAIL"))
                  for r in rows[arm] if r["qid"] == q["id"]]
            return ",".join(vs) or "-"
        L.append(f"| {q['id']} ({q['class']}) | {q['gold'][:60]} | " + " | ".join(cell(a) if a in rows else "-" for a in ("steroid", "mem0")) + " |")
    (out / "report.md").write_text("\n".join(L))
    (out / "summary.json").write_text(json.dumps({"summary": summ, "projection": proj, "per_add_usd": per_add}, indent=1, default=float))
    print("\n".join(L[:12]))
    print(f"\nreport: {out/'report.md'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--phase", required=True)
    r.add_argument("--units")
    r.add_argument("--split", default="rehearsal")
    r.add_argument("--questions", required=True)
    r.add_argument("--runs", type=int, default=1)
    r.add_argument("--conc", type=int, default=4)
    r.add_argument("--steroid-conc", type=int, default=2)
    r.add_argument("--arms", default="steroid,mem0", help="comma list; study-2 phases run 'steroid' only (Mem0 answers are reused)")
    r.add_argument("--no-judge", action="store_true", help="write answers only; judge later in one batch (study 2)")
    rp = sub.add_parser("report", help="write the report for a phase over a question file (no model calls)")
    rp.add_argument("--phase", required=True)
    rp.add_argument("--questions", required=True)
    rp.add_argument("--arms", default="steroid,mem0")
    bt = sub.add_parser("batches", help="split a question file into k batches, round-robin over a seeded order")
    bt.add_argument("--questions", required=True)
    bt.add_argument("--k", type=int, default=3)
    a = ap.parse_args()
    if a.cmd == "run":
        asyncio.run(run(a))
    elif a.cmd == "report":
        write_report(a.phase, [json.loads(l) for l in Path(a.questions).open() if l.strip()], tuple(a.arms.split(",")))
    else:
        make_batches(Path(a.questions), a.k)
