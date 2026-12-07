#!/usr/bin/env bash
# Headless Copilot JUDGE: grades one judge chunk with one model; writes verdict lines to judge/out_<tag>/<chunk>.jsonl
#   tools/copilot_judge.sh <model> <chunk-file-path> <tag>
set -u
MODEL="$1"; CHUNK="$2"; TAG="$3"
QV=${BENCH_QVERIFY_DIR:-$(cd "$(dirname "$0")/.." && pwd)/../steroid-recall-bench-data/qverify}
NAME=$(basename "$CHUNK"); OUTD="$QV/judge/out_$TAG"; OUT="$OUTD/$NAME"; mkdir -p "$OUTD" "$QV/logs"
[ -s "$OUT" ] && { echo "skip $TAG $NAME"; exit 0; }
WORK=$(mktemp -d /tmp/qv-judge.XXXXXX); cp "$CHUNK" "$WORK/items.jsonl"; cp "$QV/judge/RULES.md" "$WORK/RULES.md"
N_IN=$(grep -c '"key"' "$WORK/items.jsonl")
PROMPT='You are a grader. Read RULES.md and follow it exactly. items.jsonl has one JSON object per line with fields key, kind, question, correct_answer, response. Judge EVERY item independently. Read only files in the current folder; do not create or modify files. OUTPUT: print ONLY JSON lines, one per item, each exactly {"key": "<same key copied exactly>", "verdict": "PASS" or "FAIL"} and nothing else.'
START=$(date +%s)
( cd "$WORK" && copilot -p "$PROMPT" --model "$MODEL" -s --no-auto-update --no-custom-instructions --no-ask-user \
    --allow-all-tools --deny-tool 'shell' --deny-tool 'write' 2> "$WORK/stderr.txt" ) > "$WORK/stdout.txt"
N=$(grep -c '"key"' "$WORK/stdout.txt" || true)
[ "$N" -gt 0 ] && cp "$WORK/stdout.txt" "$OUT"
echo "[$(date +%T)] judge=$TAG($MODEL) $NAME out=$N/$N_IN secs=$(( $(date +%s) - START ))" | tee -a "$QV/logs/copilot_judge.log"
rm -rf "$WORK"
