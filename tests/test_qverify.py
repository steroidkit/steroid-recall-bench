import json
from pathlib import Path

from harness import qverify


def test_vote_majority_rules():
    assert qverify.vote(["PASS", "PASS", "PASS", "FAIL", "FAIL"])["verdict"] == "VERIFIED"
    assert qverify.vote(["PASS", "PASS", "FAIL", "FAIL", "FAIL"])["verdict"] == "REJECTED"
    assert qverify.vote(["PASS", "MISSING", "MISSING"])["verdict"] == "TOO_FEW_VOTES"
    assert qverify.vote(["PASS", "PASS", "FAIL", "MISSING", "MISSING"])["verdict"] == "VERIFIED"   # 2 of 3 answered
    assert qverify.vote(["PASS", "PASS", "MISSING"])["verdict"] == "VERIFIED"                      # two voters: unanimity
    assert qverify.vote(["PASS", "FAIL", "MISSING"])["verdict"] == "REJECTED"


def test_blind_batches_never_contain_gold_or_class(tmp_path, monkeypatch):
    monkeypatch.setattr(qverify, "QV", tmp_path)
    q = [{"id": "u:001", "unit": "u", "class": "unanswerable", "question": "Which cloud runs CI?", "gold": "SECRET-GOLD"}]
    monkeypatch.setattr(qverify, "_jl", lambda p: q if "dev.jsonl" in str(p) else [])
    monkeypatch.setattr(qverify.json, "loads", json.loads)
    # no units to render: stub the manifest read
    (tmp_path / "units" / "u").mkdir(parents=True)
    (tmp_path / "units" / "u" / "INDEX.md").write_text("x")
    man = tmp_path / "man.json"
    man.write_text(json.dumps({"units": [{"id": "u", "sessions": []}]}))
    real_read = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: man.read_text() if self.name == "manifest.json" else real_read(self, *a, **k))
    qverify.pack("dev")
    batch = json.loads(next((tmp_path / "batches").glob("*.json")).read_text())
    assert batch["questions"] == [{"id": "u:001", "question": "Which cloud runs CI?"}]
    assert "SECRET-GOLD" not in json.dumps(batch) and "unanswerable" not in json.dumps(batch)


def test_parse_objects_is_tolerant():
    t = '```json\n{"id":"a","found":true}{"id":"b","found":false}\n```\nDONE 2/2\n{"id":"c","answer":"x {y}"}'
    assert [o["id"] for o in qverify.parse_objects(t)] == ["a", "b", "c"]


def test_stage_a_passage_includes_edited_paths_and_no_gold(tmp_path, monkeypatch):
    monkeypatch.setattr(qverify, "ROOT", tmp_path)
    monkeypatch.setattr(qverify, "QV", tmp_path / "qv")
    (tmp_path / "questions" / "windows").mkdir(parents=True)
    q = {"id": "u:001", "wid": "u-w000", "unit": "u", "class": "tool-input", "question": "Which file did we change?", "gold": "SECRET-GOLD.go"}
    (tmp_path / "questions" / "dev.jsonl").write_text(json.dumps(q))
    w = {"wid": "u-w000", "date": "2026-05-01", "title": "t", "user": "u", "assistant_text": "a", "tool_lines": ["[tool Edit: {}]"], "edit_paths": ["src/a.go"]}
    (tmp_path / "questions" / "windows" / "u.jsonl").write_text(json.dumps(w))
    qverify.pack_a("dev")
    b = json.loads(next((tmp_path / "qv" / "batches").glob("A-*.json")).read_text())
    item = b["questions"][0]
    assert item["passage"]["files_edited_by_tool_calls"] == ["src/a.go"]
    assert "SECRET-GOLD" not in json.dumps(b) and "tool-input" not in json.dumps(b) and b["stage"] == "A"


def test_stage_b_vote_is_unanimous():
    assert qverify.vote_b(["PASS", "PASS"])["verdict"] == "VERIFIED"
    assert qverify.vote_b(["PASS", "FAIL"])["verdict"] == "REJECTED"
    assert qverify.vote_b(["PASS", "MISSING"])["verdict"] == "TOO_FEW_VOTES"


def test_assemble_replaces_from_spare_same_unit_and_class_first():
    mk = lambda i, u, c: {"id": i, "unit": u, "class": c}
    dev, test = [mk("d1", "u1", "fact")], [mk("t1", "u1", "fact"), mk("t2", "u2", "temporal"), mk("t3", "u2", "decision")]
    spare = [mk("s1", "u2", "fact"), mk("s2", "u1", "fact"), mk("s3", "u2", "temporal"), mk("sBAD", "u1", "decision")]
    bad = {"t1", "t3", "sBAD"}
    fd, ft, left, repl = qverify.assemble(dev, test, spare, lambda q: q["id"] not in bad)
    assert [q["id"] for q in ft] == ["s2", "t2"] and [q["id"] for q in fd] == ["d1"]   # t1 -> same unit+class (s2); t3 had no verified decision spare
    assert ("t3", None) in repl and {q["id"] for q in left} == {"s1", "s3", "sBAD"}


def test_gpt4o_voter_is_excluded_and_retired():
    import pytest, asyncio
    assert "A-gpt4o" in qverify.EXCLUDED_VOTERS
    with pytest.raises(SystemExit):
        asyncio.run(qverify.run_gpt4o("dev"))


def test_judge_rules_cover_abstention_both_ways():
    r = qverify.JUDGE_RULES
    assert "ANSWERABLE" in r and "UNANSWERABLE" in r and "NOT FOUND" in r and "core fact" in r


def test_combine_verdicts_gpt_first_with_second_opinion_and_tiebreak():
    det = {"d1": "FAIL"}
    gpt = {"a": "PASS", "b": "FAIL", "c": "FAIL", "e": "FAIL", "d1": "PASS"}
    claude = {"b": "FAIL", "c": "PASS"}
    v, pending = qverify.combine_verdicts(claude, gpt, {}, det)
    assert v == {"a": "PASS", "b": "FAIL", "d1": "FAIL"}            # rule wins over any judge; GPT PASS final; FAIL confirmed by Claude
    assert pending == ["c", "e"]                                     # c: dispute w/o tie-break; e: no second opinion yet
    v2, p2 = qverify.combine_verdicts(claude, gpt, {"c": "PASS"}, det)
    assert v2["c"] == "PASS" and p2 == ["e"]


def test_det_verdict_rules():
    dv = qverify.det_verdict
    assert dv("unanswerable", "Not discussed ...", "NOT FOUND", False) == "PASS"
    assert dv("unanswerable", "Not discussed ...", "We used Postgres 15", True) == "FAIL"
    assert dv("fact", "gold", "NOT FOUND", False) == "FAIL"
    assert dv("temporal", "2026-05-13: did X", "It was on 2026-05-13.", True) == "PASS"
    assert dv("temporal", "2026-05-13: did X", "2026-05-14", True) == "FAIL"
    assert dv("tool-input", "internal/gitproto/push.go (and push_test.go)", "push.go", True) == "PASS"
    assert dv("tool-input", ".github/workflows/deploy-staging.yml (plus x)", "deploy-production.yml", True) == "FAIL"
    assert dv("decision", "because X", "because X", True) is None
