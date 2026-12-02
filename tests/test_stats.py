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
