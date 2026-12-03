import sqlite3

from harness import steroid_run


def test_delta_reads_cost_and_tokens_from_the_right_columns(tmp_path):
    db = tmp_path / "opencode.db"
    con = sqlite3.connect(db)
    con.execute("create table session_v2 (id text, time_created integer, cost real, tokens_input integer, tokens_output integer, tokens_cache_read integer)")
    con.execute("insert into session_v2 values ('a', 1, 0.0138, 5464, 14, 0)")
    con.execute("insert into session_v2 values ('b', 2, 0.0917, 34693, 491, 100)")
    con.commit(); con.close()
    ctx = {"db": db}
    rows = steroid_run._rows(ctx)
    before = {"a": rows["a"]}
    d = steroid_run._delta(before, rows)
    assert d["calls"] == 1 and d["in"] == 34693 and d["out"] == 491 and d["usd"] == 0.0917
    assert d["steps"][0]["cache_read"] == 100


def test_infra_detection():
    z = {"calls": 0}
    assert steroid_run._is_infra("Recalling OpenCode history, but OpenCode didn't respond", False, {"calls": 3})
    assert steroid_run._is_infra("fine", False, z)          # no model call at all = nothing was answered
    assert not steroid_run._is_infra("A real answer", False, {"calls": 2})


def test_zero_token_timeout_is_infra_but_slow_real_answer_is_not():
    t = "Recalling Claude Code history, but it timed out after 75s — skipping Claude Code."
    assert steroid_run._is_infra(t, False, {"calls": 1, "in": 0})
    assert not steroid_run._is_infra(t, False, {"calls": 2, "in": 12000})   # tokens were used: product behaviour, counts as wrong
