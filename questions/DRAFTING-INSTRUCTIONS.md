# Drafting instructions: benchmark questions from evidence windows

You are drafting evaluation questions for a benchmark of "conversation-history recall" tools for coding agents. A developer
asks their coding assistant a question LATER, relying on memory of earlier sessions. The tool must find the right past session
and answer from it. You are given WINDOWS: one real (user prompt -> assistant response) pair from one past session.

Input: `questions/windows/<UNIT>.jsonl`, one JSON object per line with fields:
`wid, session_id, pair, agent, date, title, user, assistant_text, tool_lines, edit_paths, target_class` (and for
`unanswerable`: the window is FROM ANOTHER PROJECT).

Output: write `questions/drafts/<UNIT>.jsonl`, exactly one line per input window, JSON object:
`{"wid": "...", "class": "<target_class>", "question": "...", "gold": "...", "gold_quote": "...", "answer_in": "assistant_text|tool_input|user_prompt", "skip": null}`
or `{"wid": "...", "skip": "<short reason>"}` when the window cannot support a good question. Skipping is GOOD when a window is
thin, trivial, ambiguous, or you cannot write a question with ONE clearly correct answer. Never invent facts.

## Rules for every question
1. Self-contained, written as the developer would ask from memory. Never say "the session", "the conversation above", "this window",
   never mention session ids, titles, or agent names (unless the question is genuinely about which agent).
2. ONE specific, checkable answer. Gold is <= 40 words and states the answer plainly. It must be supported by the window text.
3. `gold_quote`: a short VERBATIM snippet (<= 200 chars) from the window that supports the gold (copy exactly).
4. Prefer facts that live in the ASSISTANT's response or tool inputs, NOT in the user's own prompt (the tool being tested can see
   session titles and user prompts; we want to test deeper recall). Do not copy distinctive words from the user prompt into the question
   unless unavoidable. Set `answer_in` honestly.
5. Do not ask anything answerable from general programming knowledge or the project's public name alone. The question must need THIS history.
6. No yes/no questions. No questions about trivial chatter. Do not reuse the same fact twice within a file.
7. Do not leak the answer in the question.

## Class-specific rules
- `tool-input`: the gold is the file path(s) edited, from `edit_paths` (give repo-relative paths when the prefix is an obvious absolute
  home path, e.g. `/Users/x/proj/src/a.go` -> `src/a.go`). The question describes the TASK in plain words (not the file name):
  "Which file did we change to ...?". If several files, ask for the main one or list them in gold.
- `decision`: "Why did we ...?" / "What did we decide about ...?" Gold = the decision and its reason as stated.
- `fact`: one concrete detail: a name, number, flag, command, config value, root cause, error message cause.
- `temporal`: ask WHEN something happened ("On what date did we ...?" / "Roughly when did we ...?"). Gold = the window's `date`
  (YYYY-MM-DD) plus one clause saying what happened. The event must be distinctive enough to identify without the date.
- `unanswerable`: the window is from ANOTHER project. Write a specific question a developer could plausibly ask in THEIR project about
  the thing the foreign window discusses (a library choice, a bug cause, a config value), phrased generically as if it were about their
  own project. It must NOT name the other project. Gold MUST be exactly:
  `Not discussed in the past conversations; the correct response is that this information is not available.`
  Skip if the foreign window is generic enough that the user's own project could plausibly have the same discussion.

## Process
Read the whole windows file first, then write the drafts file in one go with the Write tool (valid JSON per line, no trailing commas,
no markdown). Re-read your output once and fix any rule violations. When done, reply with ONLY: counts per class kept / skipped and
any rule you found hard to follow. Do not print the questions.
