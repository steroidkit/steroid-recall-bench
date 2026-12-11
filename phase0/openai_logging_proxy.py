#!/usr/bin/env python3
"""OpenAI logging proxy for the Mem0 side of the benchmark.

Forwards every request to https://api.openai.com unchanged (the caller's own
Authorization header is passed through; this process never reads, stores or logs a
key) and appends ONE line per call to a JSONL ledger: time, tag, path, model,
token counts and the list-price USD cost. Bound to 127.0.0.1 only.

  openai_logging_proxy.py --ledger LEDGER.jsonl [--port 8899] [--tag mem0-toy] [--cap-usd 5]

Point clients at it with OPENAI_BASE_URL=http://127.0.0.1:8899/v1 (or .../t/<tag>/v1 to tag a call) (from a Docker
container: http://host.docker.internal:8899/v1). --cap-usd refuses further calls (HTTP 429)
once the ledger total for this proxy run passes the cap: a hard spend stop.
Streaming responses are passed through but cannot be priced; they are logged with
"streamed": true so nothing is silently uncounted.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import time
from pathlib import Path

from aiohttp import ClientSession, ClientTimeout, web

# BENCH_PROXY_UPSTREAM lets tests point the proxy at a local stub (no OpenAI call); the default is OpenAI.
UPSTREAM = os.environ.get("BENCH_PROXY_UPSTREAM", "https://api.openai.com")
# USD per 1M tokens: (input, cached input, output). Official list prices, 2026-12-02.
PRICES = {
    "gpt-4o-mini": (0.15, 0.075, 0.60),
    "gpt-4o": (2.50, 1.25, 10.00),
    "text-embedding-3-small": (0.02, 0.02, 0.0),
}
def usage_from_sse(tail: bytes) -> tuple[dict, str]:
    """(usage, model) from the last event of a streamed response that carries one (Responses API `response.completed`, or a chat-completions
    final chunk with `usage`). Empty when the stream has none."""
    usage, model = {}, ""
    for line in tail.decode("utf-8", "replace").splitlines():
        if not line.startswith("data:") or '"usage"' not in line:
            continue
        try:
            j = json.loads(line[5:].strip())
        except ValueError:
            continue
        u = j.get("usage") or (j.get("response") or {}).get("usage")
        if u:
            usage, model = u, j.get("model") or (j.get("response") or {}).get("model") or model
    return usage, model


HOP = {"host", "content-length", "connection", "transfer-encoding", "accept-encoding"}


def price_for(model: str) -> tuple[float, float, float] | None:
    for name in sorted(PRICES, key=len, reverse=True):  # longest prefix first: mini before 4o
        if model.startswith(name):
            return PRICES[name]
    return None


def cost_usd(model: str, usage: dict) -> float | None:
    p = price_for(model)
    if not p or not usage:
        return None
    pin = usage.get("prompt_tokens", usage.get("input_tokens", 0)) or 0
    cached = (((usage.get("prompt_tokens_details") or usage.get("input_tokens_details")) or {}).get("cached_tokens", 0)) or 0
    out = usage.get("completion_tokens", usage.get("output_tokens", 0)) or 0
    return round(((pin - cached) * p[0] + cached * p[1] + out * p[2]) / 1e6, 6)


def make_app(ledger: Path, tag: str, cap: float | None) -> web.Application:
    state = {"spent": 0.0, "calls": 0}

    async def handle(request: web.Request) -> web.StreamResponse:
        if cap is not None and state["spent"] >= cap:
            return web.json_response({"error": {"message": f"proxy spend cap ${cap} reached", "type": "cap"}}, status=429)
        body = await request.read()
        # per-request tag: /t/<tag>/v1/... (tag is logged, then stripped before forwarding)
        path_qs, call_tag = request.path_qs, tag
        m = re.match(r"^/t/([^/]+)(/.*)$", path_qs)
        if m:
            call_tag, path_qs = m.group(1), m.group(2)
        try:
            req_json = json.loads(body) if body else {}
        except ValueError:
            req_json = {}
        headers = {k: v for k, v in request.headers.items() if k.lower() not in HOP}
        t0 = time.time()
        async with ClientSession(timeout=ClientTimeout(total=900)) as s:
            async with s.request(request.method, UPSTREAM + path_qs, data=body, headers=headers) as up:
                if req_json.get("stream"):
                    resp = web.StreamResponse(status=up.status, headers={"content-type": up.headers.get("content-type", "text/event-stream")})
                    await resp.prepare(request)
                    tail = b""
                    async for chunk in up.content.iter_any():
                        await resp.write(chunk)
                        tail = (tail + chunk)[-65536:]   # the usage event is among the last ones
                    await resp.write_eof()
                    row = {"streamed": True, "status": up.status}
                    data = None
                    s_usage, s_model = usage_from_sse(tail)
                else:
                    data = await up.read()
                    resp = web.Response(status=up.status, body=data, headers={"content-type": up.headers.get("content-type", "application/json")})
                    row = {"streamed": False, "status": up.status}
        usage, model = {}, req_json.get("model", "")
        if req_json.get("stream") and s_usage:
            usage, model = s_usage, s_model or model
        if data:
            try:
                j = json.loads(data)
                usage, model = j.get("usage") or {}, j.get("model") or model
            except ValueError:
                pass
        c = cost_usd(model, usage)
        row.update({"ts": round(t0, 3), "secs": round(time.time() - t0, 2), "tag": call_tag, "path": path_qs.split("?")[0], "req_bytes": len(body),
                    "model": model, "usage": usage, "usd": c})
        if c is None and up.status == 200:   # no usage or an unpriced model (streams without a usage event are flagged too)
            row["unpriced"] = True
        state["spent"] += c or 0.0
        state["calls"] += 1
        with ledger.open("a") as f:
            f.write(json.dumps(row) + "\n")
        return resp

    app = web.Application(client_max_size=64 * 1024 * 1024)
    app.router.add_route("*", "/{tail:.*}", handle)
    return app


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", required=True, type=Path)
    ap.add_argument("--port", type=int, default=8899)
    ap.add_argument("--tag", default="untagged")
    ap.add_argument("--cap-usd", type=float, default=None)
    a = ap.parse_args()
    a.ledger.parent.mkdir(parents=True, exist_ok=True)
    web.run_app(make_app(a.ledger, a.tag, a.cap_usd), host="127.0.0.1", port=a.port, print=lambda *_: None)
