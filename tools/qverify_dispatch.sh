#!/usr/bin/env bash
# Dispatch blind verification batches to ONE voter pane at a time (sequential batches, one voter per invocation).
#   tools/qverify_dispatch.sh <voter-name> <pane-label> <set> [batch-glob]
# Uses only `herdr agent prompt` (never send-keys), resolves the pane by label inside THIS tab, never answers a blocked dialog.
set -u
VOTER="$1"; LABEL="$2"; SET="$3"; GLOB="${4:-*}"
QV=${BENCH_QVERIFY_DIR:-$(cd "$(dirname "$0")/.." && pwd)/../steroid-recall-bench-data/qverify}
test "${HERDR_ENV:-}" = 1 || { echo "not inside Herdr"; exit 1; }
peer() { herdr pane list --workspace "$HERDR_WORKSPACE_ID" | jq -r --arg l "$1" --arg t "$HERDR_TAB_ID" \
  '[.result.panes[] | select(.tab_id == $t and ((.label // "") | ascii_downcase) == ($l | ascii_downcase))] | if length==1 then .[0].pane_id else empty end'; }
PANE=$(peer "$LABEL"); [ -n "$PANE" ] || { echo "no unique pane labelled $LABEL"; exit 2; }
ME=$(herdr pane current --current | jq -r .result.pane.pane_id)
mkdir -p "$QV/answers/$VOTER" "$QV/logs"; LOG="$QV/logs/$VOTER.log"
echo "[$(date +%T)] voter=$VOTER pane=$PANE set=$SET" >> "$LOG"

for B in "$QV"/batches/${GLOB}__${SET}__*.json; do
  NAME=$(basename "$B" .json); UNIT=$(jq -r .unit "$B"); N=$(jq '.questions|length' "$B"); OUT="$QV/answers/$VOTER/$NAME.jsonl"
  have() { [ -f "$OUT" ] && [ "$(grep -c '"id"' "$OUT")" -ge "$N" ]; }
  have && { echo "[$(date +%T)] skip $NAME (done)" >> "$LOG"; continue; }
  STG=$(jq -r '.stage // "B"' "$B")
  if [ "$STG" = "A" ]; then
  MSG=$(cat <<EOF
[from: eval ($ME) → $LABEL] reply-to: eval
Task: answer $N questions about past coding sessions of one developer, each from its own short passage (read-only; no code changes).
Context: File $B holds $N items; each has an id, a question and a passage (session date and title, the user message, the assistant reply, tool calls). The passage is your ONLY source.
Ask: for EACH item write one JSON object per line to $OUT with exactly these fields:
{"id": "<item id>", "found": true|false, "answer": "<answer in 40 words or fewer>"}
If the passage does not contain the answer, set found=false and answer="NOT FOUND". Never guess and never use outside knowledge. For "when" questions use the session date (YYYY-MM-DD); for "which file" questions give the repo-relative path(s).
Constraints: read only $B; do not open any other file; do not modify anything except $OUT (create it; the folder exists). Do not run git or install anything.
Reply: when finished reply with one line only: DONE <answered>/$N <not-found count>.
EOF
)
  else
  MSG=$(cat <<EOF
[from: eval ($ME) → $LABEL] reply-to: eval
Task: blind lookup of $N questions in past coding-session transcripts of one developer (read-only research, no code changes).
Context: Folder $QV/units/$UNIT/ holds the past coding sessions of that developer as markdown files; INDEX.md lists each file with its session date, agent and title. The questions are in $B (fields: id, question).
Ask: for EACH question, find the answer using ONLY the files in that folder (use grep/search, then read around the hits). Write one JSON object per line to $OUT with exactly these fields:
{"id": "<question id>", "found": true|false, "answer": "<answer in 40 words or fewer>", "where": "<file name> T<turn number>"}
If the sessions do not contain the answer, set found=false, answer="NOT FOUND" and where="". Some questions have NO answer in the files; that is expected, so never guess and never use outside knowledge.
For "when" questions, give the date from INDEX.md of the session where it happened (YYYY-MM-DD). For "which file" questions give the repo-relative file path(s).
Constraints: read only $QV/units/$UNIT/ and the batch file; do not open any other file or folder; do not modify anything except $OUT (create it; the folder exists). Do not run git or install anything.
Reply: when finished, reply with one line only: DONE <answered>/$N <not-found count>. I read the output file.
EOF
)
  fi
  for TRY in 1 2; do
    echo "[$(date +%T)] -> $NAME try $TRY" >> "$LOG"
    herdr agent prompt "$PANE" "$MSG" --wait --timeout 1500000 >> "$LOG" 2>&1
    rc=$?
    have && break
    echo "[$(date +%T)] incomplete after try $TRY (rc=$rc, lines=$( [ -f "$OUT" ] && grep -c '"id"' "$OUT" || echo 0)/$N)" >> "$LOG"
    ST=$(herdr agent get "$PANE" 2>/dev/null | jq -r '.result.agent.agent_status // empty'); echo "pane status: $ST" >> "$LOG"
    [ "$ST" = "blocked" ] && { echo "[$(date +%T)] PANE BLOCKED on a dialog - not touching it, stopping this voter" >> "$LOG"; exit 3; }
    MSG="[from: eval ($ME) → $LABEL] reply-to: eval
Reminder: your answers file $OUT is missing or incomplete (need $N JSON lines, one per question in $B). Please finish it now using only $QV/units/$UNIT/. Reply DONE <answered>/$N <not-found>."
  done
  echo "[$(date +%T)] $NAME: $( [ -f "$OUT" ] && grep -c '"id"' "$OUT" || echo 0)/$N lines" >> "$LOG"
done
echo "[$(date +%T)] voter $VOTER finished set $SET" >> "$LOG"
