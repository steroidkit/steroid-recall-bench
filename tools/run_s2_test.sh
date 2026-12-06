#!/usr/bin/env bash
# Study 2, Step C (frozen primary): Steroid 0.4.4 on the 300 test questions x 3 runs, in 3 batches of 100 with a study-2 spend
# check before each batch (cap USD 250, +35 headroom required). Answers only; judging happens once for all three answer sets
# (harness.s2_judge), then the pre-registered analysis (harness.s2_analyze).
set -u
cd /Users/aaashish/Projects/steroidkit/steroid-recall-bench
PY=../steroid-recall-bench-data/venv-bench/bin/python
L=../steroid-recall-bench-data/ledgers
spend() { $PY -I -c "import sys; sys.path.insert(0,'.'); from harness import common; print(f'{common.check_cap(extra=$1, phase=\"s2test\"):.2f}')"; }
for K in 1 2 3; do
  S=$(spend 35) || { echo "STOP: study-2 cap would be exceeded before batch $K"; exit 4; }
  echo "=== study-2 spend before batch $K: \$$S (cap 250)"
  $PY -m harness.pipeline run --phase s2test --split test --questions questions/final_test_batch_$K.jsonl --runs 3 --arms steroid --steroid-conc 3 --no-judge \
    || { echo "STOP: batch $K exited non-zero"; exit 5; }
  echo "=== batch $K done at $(date +%T)"
done
S=$(spend 25) || { echo "STOP: no room to judge under the cap"; exit 4; }
$PY -I phase0/openai_logging_proxy.py --ledger $L/s2judge.jsonl --port 8899 --tag s2judge --cap-usd 25 &
PROXY=$!
for i in $(seq 1 20); do lsof -iTCP:8899 -sTCP:LISTEN >/dev/null 2>&1 && break; sleep 1; done
$PY -m harness.s2_judge --questions questions/final_test.jsonl; rc=$?
kill $PROXY; wait $PROXY 2>/dev/null
[ $rc -eq 0 ] || { echo "STOP: judging exited $rc"; exit 6; }
$PY -m harness.s2_analyze --questions questions/final_test.jsonl
echo "=== STUDY 2 PRIMARY COMPLETE at $(date +%T); study-2 spend: \$$($PY -I -c "import sys; sys.path.insert(0,'.'); from harness import common; print(common.study2_total())")"
