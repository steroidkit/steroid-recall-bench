"""Logging proxy: streamed usage is parsed (OpenCode streams) and priced; Responses-API field names are understood."""
import json

from phase0 import openai_logging_proxy as P


def test_cost_reads_responses_api_usage_and_cached_tokens():
    u = {"input_tokens": 10000, "input_tokens_details": {"cached_tokens": 4000}, "output_tokens": 500}
    assert P.cost_usd("gpt-4o-2024-08-06", u) == round((6000 * 2.5 + 4000 * 1.25 + 500 * 10) / 1e6, 6)
    assert P.cost_usd("some-unpriced-model", u) is None


def test_usage_from_sse_takes_the_completed_event():
    ev1 = 'data: {"type":"response.output_text.delta","delta":"hi"}'
    done = {"type": "response.completed", "response": {"model": "gpt-4o-2024-08-06", "usage": {"input_tokens": 8, "output_tokens": 2}}}
    tail = ("event: x\n" + ev1 + "\n\nevent: response.completed\ndata: " + json.dumps(done) + "\n\n").encode()
    usage, model = P.usage_from_sse(tail)
    assert usage == {"input_tokens": 8, "output_tokens": 2} and model == "gpt-4o-2024-08-06"
    assert P.usage_from_sse(b"data: not json\n\ndata: {\"x\": 1}\n") == ({}, "")
