#!/usr/bin/env bash
# Headless Copilot juror: runs ONE batch with ONE model in a throwaway dir (outside any project, so the session is not filed
# under steroid_client), with ONLY that batch's files copied in, shell denied, answers printed to stdout and saved.
#   tools/copilot_juror.sh <model> <batch-name> [unit-folder-for-stage-B]
set -u
MODEL="$1"; BATCH="$2"; UNIT="${3:-}"
QV=${BENCH_QVERIFY_DIR:-$(cd "$(dirname "$0")/.." && pwd)/../steroid-recall-bench-data/qverify}
VOTER="$( [ -n "$UNIT" ] && echo B || echo A )-copilot-${MODEL}"
OUT="$QV/answers/$VOTER/${BATCH#A-}.jsonl"
mkdir -p "$QV/answers/$VOTER" "$QV/logs"
[ -s "$OUT" ] && { echo "skip $VOTER $BATCH"; exit 0; }
WORK=$(mktemp -d /tmp/qv-juror.XXXXXX); cp "$QV/batches/$BATCH.json" "$WORK/questions.json"
if [ -n "$UNIT" ]; then
  cp -R "$QV/units/$UNIT" "$WORK/sessions"
  ASK='The folder sessions/ holds one developer'"'"'s past coding sessions as markdown files (sessions/INDEX.md lists each file with its session date, agent and title). questions.json lists questions (id, question). For EACH question find the answer using ONLY the files in sessions/ (search for distinctive terms, then read around the hits). Some questions have NO answer there; that is expected: then found=false and answer="NOT FOUND". Search by several distinctive terms before concluding NOT FOUND. For "when" questions give the session date from INDEX.md (YYYY-MM-DD); for "which file" questions give repo-relative path(s).'
else
  ASK='questions.json holds items, each with an id, a question and a passage (session date and title, the user message, the assistant reply, tool calls, files edited by tool calls). For EACH item answer using ONLY its passage. If the passage does not contain the answer: found=false and answer="NOT FOUND". For "when" questions use the session date (YYYY-MM-DD); for "which file" questions give repo-relative path(s).'
fi
PROMPT="$ASK Never guess and never use outside knowledge. Read only files in the current folder. Do not create or modify any file. OUTPUT: print ONLY JSON lines, one per question, each exactly {\"id\": \"<id>\", \"found\": true|false, \"answer\": \"<answer in 40 words or fewer>\"} and nothing else."
START=$(date +%s)
( cd "$WORK" && copilot -p "$PROMPT" --model "$MODEL" -s --no-auto-update --no-custom-instructions --no-ask-user \
    --allow-all-tools --deny-tool 'shell' --deny-tool 'write' 2> "$WORK/stderr.txt" ) > "$WORK/stdout.txt"
RC=$?
N=$(grep -c '"id"' "$WORK/stdout.txt" || true)
if [ "$N" -gt 0 ]; then cp "$WORK/stdout.txt" "$OUT"; fi
echo "[$(date +%T)] $VOTER $BATCH rc=$RC lines=$N secs=$(( $(date +%s) - START ))" | tee -a "$QV/logs/copilot.log"
[ "$N" -gt 0 ] || { echo "--- stderr:"; head -c 600 "$WORK/stderr.txt"; echo "--- stdout:"; head -c 400 "$WORK/stdout.txt"; }
rm -rf "$WORK"
