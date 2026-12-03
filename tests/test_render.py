import json

from harness import render


def _write(tmp_path, lines):
    p = tmp_path / "s.jsonl"
    p.write_text("\n".join(json.dumps(x) for x in lines))
    return p


def test_claude_drops_tool_results_meta_and_commands(tmp_path):
    p = _write(tmp_path, [
        {"type": "ai-title", "aiTitle": "Fix the build"},
        {"type": "user", "timestamp": "2026-05-01T10:00:00Z", "message": {"role": "user", "content": "why does CI fail?"}},
        {"type": "assistant", "message": {"role": "assistant", "content": [
            {"type": "text", "text": "Checking."}, {"type": "tool_use", "name": "Bash", "input": {"command": "make test"}}]}},
        {"type": "user", "message": {"role": "user", "content": [{"tool_use_id": "x", "content": "HUGE OUTPUT"}]}},
        {"type": "user", "message": {"role": "user", "content": "<command-name>/model</command-name>"}},
        {"type": "user", "isMeta": True, "message": {"role": "user", "content": "meta"}},
        {"type": "user", "isSidechain": True, "message": {"role": "user", "content": "sub-agent"}},
        {"type": "user", "timestamp": "2026-05-01T10:05:00Z", "message": {"role": "user", "content": "ok fix it"}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Done."}]}},
    ])
    s = render.parse(p, "Claude Code")
    assert s["title"] == "Fix the build" and s["date"] == "2026-05-01" and s["source"] == "claude-code"
    pr = render.pairs(s)
    assert [u for u, _ in pr] == ["why does CI fail?", "ok fix it"]
    assert "Checking." in pr[0][1] and '[tool Bash: {"command": "make test"}]' in pr[0][1]
    assert "HUGE OUTPUT" not in json.dumps(pr)


def test_codex_skips_instruction_wrappers_and_keeps_tool_calls(tmp_path):
    msg = lambda role, text: {"type": "response_item", "timestamp": "2026-06-08T21:48:15Z",
                              "payload": {"type": "message", "role": role, "content": [{"type": "input_text", "text": text}]}}
    p = _write(tmp_path, [
        msg("user", "# AGENTS.md instructions for /x\n<INSTRUCTIONS>..."),
        msg("user", "add a --json flag"),
        {"type": "response_item", "timestamp": "2026-06-08T21:49:00Z",
         "payload": {"type": "function_call", "name": "shell", "arguments": "{\"cmd\": \"ls\"}"}},
        msg("assistant", "Added."),
    ])
    s = render.parse(p, "Codex")
    assert s["title"] == "add a --json flag" and s["date"] == "2026-06-08"
    pr = render.pairs(s)
    assert len(pr) == 1 and "[tool shell:" in pr[0][1] and "Added." in pr[0][1]


def test_cursor_extracts_user_query(tmp_path):
    p = _write(tmp_path, [
        {"role": "user", "message": {"content": [{"type": "text", "text": "<external_links>x</external_links>\n<user_query>\nreview this\n</user_query>"}]}},
        {"role": "assistant", "message": {"content": [{"type": "text", "text": "Reviewing."}]}},
    ])
    s = render.parse(p, "Cursor", fallback_date="2026-08-01 10:00")
    assert render.pairs(s) == [("review this", "Reviewing.")] and s["date"] == "2026-08-01"


def test_mem0_pairs_carry_header_and_cap(tmp_path):
    p = _write(tmp_path, [
        {"type": "user", "timestamp": "2026-05-01T10:00:00Z", "message": {"role": "user", "content": "x" * 20000}},
        {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": ""}]}},
    ])
    s = render.parse(p, "Claude Code")
    (u, a), = render.mem0_pairs(s)
    assert u["content"].startswith('(Session "') and "claude-code · 2026-05-01" in u["content"]
    assert len(u["content"]) == render.MAX_CHARS and a["content"] == "(tool work only)"


def test_cwd_rewrite_replaces_every_original_path():
    raw = '{"cwd": "/Users/a/repo"} {"cwd": "/Users/a/repo/sub"} cat /Users/a/repo/sub/x.go'
    out = render._rewrite(raw, "/sbx/proj")
    assert "/Users/a" not in out and out.count("/sbx/proj") == 3


def test_quotas_keep_every_agent_a_floor():
    from harness import corpus
    q = corpus.quotas({"Claude Code": 63, "Codex": 12, "Cursor": 10}, 30, 5)
    assert sum(q.values()) == 30 and q["Cursor"] >= 5 and q["Codex"] >= 5
    assert corpus.quotas({"Claude Code": 20}, 30, 5) == {"Claude Code": 20}


def test_place_native_sets_mtime_to_session_time(tmp_path, monkeypatch):
    import os
    from datetime import datetime, timezone
    swe = tmp_path / "swe"; (swe / "transcripts").mkdir(parents=True)
    (swe / "transcripts" / "s1.jsonl").write_text(
        json.dumps({"type": "user", "timestamp": "2026-05-13T10:00:00.000Z", "cwd": "/Users/a/r", "message": {"role": "user", "content": "hi"}}) + "\n" +
        json.dumps({"type": "assistant", "timestamp": "2026-05-13T10:30:00.000Z", "message": {"role": "assistant", "content": [{"type": "text", "text": "yo"}]}}))
    monkeypatch.setattr(render, "SWE", swe)
    unit = {"id": "u1", "sessions": [{"session_id": "s1", "agent": "Claude Code", "transcript_path": "transcripts/s1.jsonl",
                                      "created_at": "2026-05-13 15:30:00+05:30"}]}
    home = tmp_path / "home"
    proj = render.place_native(unit, home)
    f = next((home / ".claude" / "projects").rglob("s1.jsonl"))
    assert datetime.fromtimestamp(os.path.getmtime(f), timezone.utc).isoformat().startswith("2026-05-13T10:30:00")
    assert str(proj) in f.read_text() and "/Users/a/r" not in f.read_text()


def test_synthetic_user_turns_are_not_prompts(tmp_path):
    p = tmp_path / "s.jsonl"
    rows = [{"type": "user", "timestamp": "2026-05-01T10:00:00Z", "message": {"role": "user", "content": t}} for t in
            ["real question about the build", "<task-notification>\n<task-id>x</task-id>", "This session is being continued from a previous conversation",
             "<teammate-message teammate_id=\"a\">{}", "<bash-input>git push</bash-input>"]]
    rows.insert(1, {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "answer"}]}})
    p.write_text("\n".join(json.dumps(r) for r in rows))
    pr = render.pairs(render.parse(p, "Claude Code"))
    assert [u for u, _ in pr] == ["real question about the build"]


def test_record_times_ignore_quoted_timestamps_and_use_utc_fallback():
    lines = [{"type": "user", "timestamp": "2026-05-15T10:00:00Z", "message": {"content": 'tool said {"timestamp": "2026-05-20T00:00:00Z"}'}},
             {"type": "assistant", "timestamp": "2026-05-15T22:59:00Z"}]
    rt = render.record_times(lines)
    assert rt[-1].isoformat().startswith("2026-05-15T22:59")
    fb = render.record_times([{"role": "user"}], "2026-03-27 04:10:00+05:30")
    assert fb[0].date().isoformat() == "2026-03-26"          # IST created_at converted to its UTC date
