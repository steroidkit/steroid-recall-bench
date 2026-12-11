"""Study 2 (Steroid 0.4.4): sandbox/binary routing, env, readiness gate, Step-0 diagnostics, infra detection, separate spend cap."""
import json
from pathlib import Path

import pytest

from harness import common, steroid_run


def test_study2_phases_use_their_own_sandbox_and_the_044_binary():
    c = steroid_run.ctx_for("dataq", "s2dev")
    assert c["s2"] and c["root"].parent.name == "s2" and c["bin"] == Path(common.CFG["study2"]["steroid_bin"])   # the build under test
    assert steroid_run.ctx_for("dataq", "s2neg")["root"] == c["root"]          # one sandbox per unit for all study-2 phases
    old = steroid_run.ctx_for("dataq", "test")
    assert not old["s2"] and old["root"].parent.name == "test" and "0.4.2" in str(old["bin"])


def test_study2_env_pins_pack_rerank_daemon_marker_and_onnx_telemetry_off():
    e = steroid_run.env_for(steroid_run.ctx_for("dataq", "s2dev"))
    assert e["STEROID_MODEL_PACK"] == common.CFG["study2"]["model_pack"] and e["STEROID_MODEL_PACK_AUTO"] == "0"
    assert e["STEROID_STEP0_RERANK"] == common.CFG["study2"]["rerank"] and e["STEROID_DAEMON_PROCESS"] == "1" and e["ORT_DISABLE_TELEMETRY"] == "1"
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


def test_h1_rule_floor_and_h2_wording():
    from harness import s2_analyze as A
    win = {"diff": 0.08, "ci_lo": 0.02, "ci_hi": 0.14}
    assert A.decide_h1(win, 0.92) == "WIN"
    assert A.decide_h1(win, 0.63) == "WIN on accuracy, fails the unanswerable floor"
    assert A.decide_h1({"diff": 0.04, "ci_lo": 0.01, "ci_hi": 0.07}, 0.95) == "TIE"      # below the 5-point margin
    assert A.decide_h1({"diff": -0.08, "ci_lo": -0.12, "ci_hi": -0.03}, 0.95) == "LOSS"
    assert A.decide_h2({"ci_lo": 0.1, "ci_hi": 0.3}) == "improved" and A.decide_h2({"ci_lo": -0.1, "ci_hi": 0.2}) == "no clear change"


def test_failed_runs_count_as_wrong_and_keys_carry_the_arm_label():
    from harness import s2_analyze as A
    rows = [{"unit": "u", "qid": "q1", "run": 0, "failed": False}, {"unit": "u", "qid": "q1", "run": 1, "failed": True}]
    verd = {"s044:u:q1:r0": True, "s044:u:q1:r1": True}
    assert A.scores(rows, "s044", verd) == {"q1": 0.5}


def test_same_batch_items_interleave_arms_skip_failed_and_rule_judge_dates(tmp_path):
    from harness import s2_judge as J
    q = {"t1": {"class": "temporal", "question": "when?", "gold": "2026-04-01", "evidence": {"session_span": ["2026-04-01", "2026-04-02"]}},
         "f1": {"class": "fact", "question": "what?", "gold": "x"}}
    rows = {lab: [{"unit": "u", "qid": qid, "run": 0, "failed": lab == "mem0" and qid == "f1", "answer": "On 2026-04-02 we did x"}
                  for qid in q] for lab in ("s044", "s042", "mem0")}
    items = J.items_for(rows, q)
    assert {i["key"].split(":")[0] for i in items} == {"s044", "s042", "mem0"} and len(items) == 6
    assert next(i for i in items if i["key"] == "mem0:u:f1:r0")["answer"] is None
    out = tmp_path / "j.jsonl"
    assert J.rule_judge(items, out) == 3 and J.rule_judge(items, out) == 0          # resumable
    assert all(json.loads(l)["verdict"] == "PASS" for l in out.open())


def test_study1_reference_falls_back_to_the_committed_file(monkeypatch, tmp_path):
    monkeypatch.setattr(steroid_run, "DATA", tmp_path)            # no study-1 sandboxes on this machine
    ref = steroid_run.study1_index("dataq")
    assert sum(len(v) for v in ref.values()) == 30 and all(isinstance(t, tuple) for d in ref.values() for t in d.values())


def test_env_overrides_paths_key_and_cap(monkeypatch, tmp_path):
    import importlib
    from harness import common
    monkeypatch.setenv("BENCH_DATA_ROOT", str(tmp_path))
    monkeypatch.setenv("BENCH_STEROID_BIN", "/opt/steroid/bin/steroid")
    monkeypatch.setenv("BENCH_MODEL_PACK", "~/.steroid/models/1")
    monkeypatch.setenv("BENCH_CAP_USD", "40")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key-not-real")
    c = importlib.reload(common)
    try:
        assert c.DATA == tmp_path and c.CFG["study2"]["steroid_bin"] == "/opt/steroid/bin/steroid"
        assert c.CFG["study2"]["model_pack"].endswith("/.steroid/models/1") and not c.CFG["study2"]["model_pack"].startswith("~")
        assert c.CFG["study2"]["hard_cap"] == 40.0 and c.openai_key() == "test-key-not-real"
        assert c.CFG["paths"]["swe_chat"] == str(tmp_path / "swe-chat/202b071f")   # configured path absent -> under the data root
    finally:
        for v in ("BENCH_DATA_ROOT", "BENCH_STEROID_BIN", "BENCH_MODEL_PACK", "BENCH_CAP_USD", "OPENAI_API_KEY"):
            monkeypatch.delenv(v)
        importlib.reload(common)


def test_clone_sandbox_keeps_home_in_the_clone_and_the_project_path_original(monkeypatch):
    monkeypatch.setenv("BENCH_SBX_CLONE", "s2d045")
    c = steroid_run.ctx_for("dataq", "s2d045c1")
    assert c["home"].parent.parent.name == "s2d045" and c["root"].parent.name == "s2d045"
    assert c["proj"].parts[-5] == "s2" and c["proj"].name == "dataq"            # original sandbox path, so the index key matches
    assert str(c["db"]).startswith(str(c["root"]))                              # OpenCode DB (the cost source) is in the clone
    monkeypatch.delenv("BENCH_SBX_CLONE")
    assert steroid_run.ctx_for("dataq", "s2d045c1")["root"].parent.name == "s2"
    monkeypatch.setenv("BENCH_SBX_CLONE", "s2d045")
    assert steroid_run.ctx_for("dataq", "test")["root"].parent.name == "test"   # study-1 phases ignore the clone setting


def test_study2_total_counts_opencode_db_and_proxy_for_a_clone_too(monkeypatch):
    """The live smoke showed OpenCode's answer request can bypass the proxy's usage log (websocket): the DB must still count against the cap."""
    monkeypatch.setattr(common, "proxy_spend", lambda: {"s2d045c1": 2.0})
    monkeypatch.setattr(common, "opencode_spend", lambda: {"s2/dataq": 5.0, "s2d045c1/dataq": 2.0})
    monkeypatch.setenv("BENCH_SBX_CLONE", "s2d045c1")
    assert common.study2_total() == 9.0
