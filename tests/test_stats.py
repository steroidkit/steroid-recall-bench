import json

import numpy as np
import pytest

from harness import stats


def test_per_question_averages_runs():
    v = [{"qid": "a", "run": 0, "pass": True}, {"qid": "a", "run": 1, "pass": False}, {"qid": "b", "run": 0, "pass": True}]
    assert stats.per_question(v) == {"a": 0.5, "b": 1.0}


def test_accuracy_by_class():
    s = {"q1": 1.0, "q2": 0.0, "q3": 1.0}
    r = stats.accuracy(s, {"q1": "fact", "q2": "fact", "q3": "tool"})
    assert r["overall"] == pytest.approx(2 / 3) and r["by_class"]["fact"] == {"acc": 0.5, "n": 2}


def test_bootstrap_known_win():
    rng = np.random.default_rng(1)
    a = {f"q{i}": float(rng.random() < 0.75) for i in range(300)}   # ~75%
    b = {f"q{i}": float(rng.random() < 0.55) for i in range(300)}   # ~55%
    boot = stats.paired_bootstrap(a, b)
    assert boot["ci_lo"] > 0 and 0.10 < boot["diff"] < 0.30
    assert stats.decide(boot) == "WIN"


def test_bootstrap_tie_and_loss_and_margin_rule():
    a = {f"q{i}": float(i % 2) for i in range(200)}
    assert stats.decide(stats.paired_bootstrap(a, dict(a))) == "TIE"          # identical arms
    b = {f"q{i}": 1.0 for i in range(200)}
    z = {f"q{i}": 0.0 for i in range(200)}
    assert stats.decide(stats.paired_bootstrap(z, b)) == "LOSS"
    # CI above 0 but diff < 5 points is NOT a win
    boot = {"ci_lo": 0.001, "ci_hi": 0.08, "diff": 0.04}
    assert stats.decide(boot) == "TIE"


def test_bootstrap_resamples_questions_and_is_seeded():
    a = {f"q{i}": float(i % 3 == 0) for i in range(60)}
    b = {f"q{i}": float(i % 4 == 0) for i in range(60)}
    assert stats.paired_bootstrap(a, b) == stats.paired_bootstrap(a, b)
    with pytest.raises(ValueError):
        stats.paired_bootstrap({"x": 1.0}, {"y": 1.0})


def test_ledger_by_tag(tmp_path):
    (tmp_path / "l.jsonl").write_text("\n".join(json.dumps(r) for r in [
        {"tag": "judge:r1:q1", "usd": 0.01, "usage": {"prompt_tokens": 100, "completion_tokens": 5}},
        {"tag": "judge:r1:q1", "usd": 0.02, "usage": {"prompt_tokens": 50, "completion_tokens": 5}},
        {"tag": "mem0ans:u:q1:r0", "usd": 0.04, "usage": {"prompt_tokens": 900, "completion_tokens": 40}},
    ]))
    t = stats.ledger_by_tag(tmp_path, "judge")
    assert t["judge:r1:q1"]["usd"] == pytest.approx(0.03) and t["judge:r1:q1"]["in"] == 150 and "mem0ans:u:q1:r0" not in t


def test_temporal_verdict_uses_session_span():
    span = ["2026-06-09", "2026-06-12"]
    assert stats.temporal_verdict("It was on 2026-06-12.", span)
    assert stats.temporal_verdict("2026-06-09", span)
    assert not stats.temporal_verdict("2026-06-13", span)
    assert not stats.temporal_verdict("2026-06-10 or maybe 2026-07-01", span)
    assert not stats.temporal_verdict("Nothing relevant found", span)


def test_pipeline_rule_judges_temporal_items(tmp_path):
    from harness import pipeline
    items = [{"key": "steroid:u:q1:r0", "answer": "On 2026-06-10.", "span": ["2026-06-09", "2026-06-12"]},
             {"key": "mem0:u:q1:r0", "answer": "2026-07-01", "span": ["2026-06-09", "2026-06-12"]},
             {"key": "steroid:u:q2:r0", "answer": "a decision", "span": None}]
    out = tmp_path / "judge.jsonl"
    pipeline.rule_judge_temporal(items, out)
    v = {json.loads(l)["key"]: json.loads(l)["verdict"] for l in out.read_text().splitlines()}
    assert v == {"steroid:u:q1:r0": "PASS", "mem0:u:q1:r0": "FAIL"}


def test_pipeline_refuses_mismatched_split(tmp_path, monkeypatch):
    import asyncio, types
    import pytest
    from harness import pipeline
    qf = tmp_path / "q.jsonl"
    qf.write_text(json.dumps({"id": "dataq:001", "unit": "dataq", "class": "fact", "question": "q", "gold": "g"}))
    monkeypatch.setattr(pipeline, "check_services", lambda *a, **k: None)
    monkeypatch.setattr(pipeline, "load_units", lambda a: [{"id": "reh-git-sync", "sessions": []}])
    args = types.SimpleNamespace(questions=str(qf), phase="x", runs=1, conc=1, steroid_conc=1, units=None, split="rehearsal")
    with pytest.raises(SystemExit):
        asyncio.run(pipeline.run(args))


def test_collect_items_ignores_answers_from_other_batches(tmp_path):
    from harness import pipeline
    (tmp_path / "steroid_u_r0.jsonl").write_text("\n".join(json.dumps(r) for r in [
        {"qid": "u:1", "unit": "u", "run": 0, "failed": False, "answer": "a"},
        {"qid": "u:2", "unit": "u", "run": 0, "failed": False, "answer": "b"}]))
    items = pipeline.collect_items(tmp_path, {"u:2": {"id": "u:2", "class": "fact", "question": "q", "gold": "g"}})
    assert [i["key"] for i in items] == ["steroid:u:u:2:r0"]
