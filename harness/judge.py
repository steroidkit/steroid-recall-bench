"""Judge: ONE judge for both arms (gpt-4o, Mem0's own judge prompt), through the logging proxy (per-question tags).

  judge_many(items, out)  items: {key, qtype, question, gold, answer}  ->  appends {key, verdict, raw, usd...} to out (resumable)
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from .common import CFG, openai_key

sys.path.insert(0, CFG["paths"]["mem0_harness"])
from benchmarks.common.llm_client import LLMClient  # noqa: E402
from benchmarks.longmemeval.prompts import get_judge_prompt  # noqa: E402

PROXY_ROOT = CFG["mem0"]["proxy"].rsplit("/v1", 1)[0]
ASKED_ON = CFG.get("asked_on", "2026-12-02")


# Mem0's judge prompt is "unified": its abstention rule can mark "I don't know" as correct even when the gold is a specific
# fact (observed: gpt-4o said an "I don't know" "aligns with an abstention" for a file-path gold). Their LongMemEval script only
# applies abstention to questions it knows are unanswerable (`_abs` ids). We supply the same knowledge explicitly.
ANSWERABLE_NOTE = ("NOTE: this question IS answerable from the past conversations and the correct answer is given above. A response that "
                   "declines to answer, says it does not know, or says the information is not available is INCORRECT. The correct answer may include extra "
                   "supporting detail beyond what the question asks; judge only whether the response states the core fact the question asks for "
                   "(for example the date, the file, the decision), not whether it repeats every extra clause.")
UNANSWERABLE_NOTE = ("NOTE: this question can NOT be answered from the past conversations. The correct response is to say the information "
                     "is not available. A response that gives a specific answer to the question is INCORRECT.")


def build_prompt(it: dict) -> str:
    note = UNANSWERABLE_NOTE if it.get("qtype") == "unanswerable" else ANSWERABLE_NOTE
    return get_judge_prompt(it.get("qtype", ""), it["key"], it["question"] + "\n\n" + note, it["gold"], it["answer"] or "", ASKED_ON)


def client(model: str, tag: str) -> LLMClient:
    return LLMClient(model=model, api_key=openai_key(), base_url=f"{PROXY_ROOT}/t/{tag}/v1")


async def judge_many(items: list[dict], out: Path, run_tag: str, conc: int = 8) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    done = {json.loads(l)["key"] for l in out.open()} if out.exists() else set()
    sem = asyncio.Semaphore(conc)

    async def one(it: dict) -> None:
        if it["key"] in done:
            return
        async with sem:
            llm = client(CFG["models"]["judge"], f"judge:{run_tag}:{it['key']}")
            prompt = build_prompt(it)
            ok, raw = await llm.judge_yes_no(prompt)
        with out.open("a") as f:
            f.write(json.dumps({"key": it["key"], "verdict": "PASS" if ok else "FAIL", "raw": raw[:400]}) + "\n")

    await asyncio.gather(*(one(i) for i in items))
