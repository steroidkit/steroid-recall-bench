#!/usr/bin/env bash
# Frozen test run: 3 batches of 100 questions, 3 runs per arm each, spend check before every batch, then the full report.
set -u
cd "$(dirname "$0")/.."
PY=${BENCH_PY:-../steroid-recall-bench-data/venv-bench/bin/python}; [ -x "$PY" ] || PY=python3
for K in 1 2 3; do
  $PY -I -c "import sys; sys.path.insert(0,'.'); from harness import common; t=common.check_cap(extra=45.0); print(f'spend before batch $K: \${t:.2f} (cap 300, +45 headroom required)')" || { echo "STOP: spend cap would be exceeded before batch $K"; exit 4; }
  $PY -m harness.pipeline run --phase test --split test --questions questions/final_test_batch_$K.jsonl --runs 3 --conc 4 --steroid-conc 2 || { echo "STOP: batch $K exited non-zero"; exit 5; }
  echo "=== batch $K done at $(date +%T)"
done
$PY -m harness.pipeline report --phase test --questions questions/final_test.jsonl
echo "=== TEST COMPLETE at $(date +%T)"
