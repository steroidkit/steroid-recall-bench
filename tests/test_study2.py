"""Study 2 (Steroid 0.4.4): sandbox/binary routing, env, readiness gate, Step-0 diagnostics, infra detection, separate spend cap."""
import json

import pytest

from harness import common, steroid_run


def test_study2_phases_use_their_own_sandbox_and_the_044_binary():
    c = steroid_run.ctx_for("dataq", "s2dev")
    assert c["s2"] and c["root"].parent.name == "s2" and c["bin"].name == "steroid-macos-arm64"
    assert steroid_run.ctx_for("dataq", "s2neg")["root"] == c["root"]          # one sandbox per unit for all study-2 phases
    old = steroid_run.ctx_for("dataq", "test")
    assert not old["s2"] and old["root"].parent.name == "test" and "0.4.2" in str(old["bin"])


def test_study2_env_pins_pack_rerank_daemon_marker_and_onnx_telemetry_off():
    e = steroid_run.env_for(steroid_run.ctx_for("dataq", "s2dev"))
    assert e["STEROID_MODEL_PACK"].endswith("/pack") and e["STEROID_MODEL_PACK_AUTO"] == "0"
    assert e["STEROID_STEP0_RERANK"] == "on" and e["STEROID_DAEMON_PROCESS"] == "1" and e["ORT_DISABLE_TELEMETRY"] == "1"
    assert e["STEROID_TELEMETRY_DISABLED"] == "1" and e["STEROID_DISABLE_AUTOUPDATE"] == "1" and e["TZ"] == "UTC"
    assert "STEROID_MODEL_PACK" not in steroid_run.env_for(steroid_run.ctx_for("dataq", "test"))


def _src(ide, turns, cov, rows=None):
    return {"ide": ide, "sessions": 0, "turns": turns, "size_kb": 1, "step0": {"keyword_rows": turns if rows is None else rows, "vector_coverage": cov}}


EXP = {"claude-code": {"a": ("2026-04-01", 3), "b": ("2026-04-02", 4)}, "codex": {"c": ("2026-04-03", 2)}}


def test_readiness_matches_study1_sessions_dates_turns_and_full_vectors():
    st = {"sources": [_src("claude-code", 7, 1.0), _src("codex", 2, 1.0)]}
    ok = steroid_run.readiness(st, EXP, EXP)
    assert ok["ok"], ok["problems"]
    drift = {"claude-code": {"a": ("2026-04-02", 3), "b": ("2026-04-02", 5)}, "codex": {}}
    bad = steroid_run.readiness({"sources": [_src("claude-code", 7, 0.5, rows=6), _src("codex", 0, 1.0)]}, EXP, drift)
    msg = " | ".join(bad["problems"])
    assert not bad["ok"] and "dates differ" in msg and "turn count" in msg and "vector coverage 0.5" in msg
    assert "keyword rows 6" in msg and "codex: sessions differ" in msg
    assert steroid_run.readiness({"sources": [_src("claude-code", 7, 1.0)]}, EXP, EXP)["problems"] == ["codex: no index"]


def test_readiness_accepts_a_moved_date_inside_the_session_span_and_lists_it():
    st = {"sources": [_src("claude-code", 7, 1.0), _src("codex", 2, 1.0)]}
    got = {"claude-code": {"a": ("2026-03-30", 3), "b": ("2026-04-02", 4)}, "codex": {"rollout-2026-04-03T01-00-00-c": ("2026-04-03", 2)}}
    exp = {"claude-code": EXP["claude-code"], "codex": {"rollout-2026-04-03T01-00-00-c": ("2026-04-03", 2)}}
    spans = {"a": ("2026-03-28", "2026-04-01"), "b": ("2026-04-02", "2026-04-02"), "c": ("2026-04-03", "2026-04-03")}
    r = steroid_run.readiness(st, exp, got, spans)
    assert r["ok"], r["problems"]
    assert r["date_differs_from_study1_inside_span"] == {"a": ("2026-04-01", "2026-03-30")}
    got["claude-code"]["a"] = ("2026-04-05", 3)                        # after the span: a real date error
    assert "outside the session span" in " ".join(steroid_run.readiness(st, exp, got, spans)["problems"])


def test_selection_summary_counts_dense_and_reranked_candidates():
    sel = {"candidates": [{"uid": "a", "bm25_rank": 1, "dense_rank": 3, "rrf": 0.03, "rerank": 1.2},
                          {"uid": "b", "bm25_rank": None, "dense_rank": 1, "rrf": 0.02, "rerank": None},
                          {"uid": "c", "bm25_rank": 2, "dense_rank": None, "rrf": 0.01, "rerank": 0.1}],
           "fallback": None, "floor_fired": False, "rerank": {"mode": "on"}, "timings_ms": {"total": 1700}}
    s = steroid_run.summarize_selection(sel)
    assert (s["n_candidates"], s["dense_candidates"], s["reranked"]) == (3, 2, 2) and s["fallback"] is None


def test_044_nothing_found_without_a_model_call_is_an_answer_not_infra():
    nf = steroid_run.NOTHING_FOUND_044
    assert not steroid_run._is_infra(nf, False, {"calls": 0, "in": 0}, {"fallback": None})
    assert steroid_run._is_infra(nf, False, {"calls": 0, "in": 0})                 # study-1 behaviour unchanged
    assert steroid_run._is_infra("an answer", False, {"calls": 0, "in": 0}, {})    # any other zero-call answer is still infra


def test_study2_cap_counts_only_study2_spend(monkeypatch):
    monkeypatch.setattr(common, "proxy_spend", lambda: {"test": 80.0, "s2dev": 3.0})
    monkeypatch.setattr(common, "opencode_spend", lambda: {"test/dataq": 40.0, "s2/dataq": 5.0})
    assert common.study2_total() == 8.0
    assert common.check_cap(phase="s2dev") == 8.0
    with pytest.raises(RuntimeError, match="study-2"):
        common.check_cap(extra=243.0, phase="s2dev")
    with pytest.raises(RuntimeError, match="study-1"):
        common.check_cap(extra=200.0)        # study-1 rule still sums everything against its own 300 cap
