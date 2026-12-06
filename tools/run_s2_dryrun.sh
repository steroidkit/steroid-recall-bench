#!/usr/bin/env bash
# Study 2, Step B (dry run): 60 dev questions x 1 run + the 21 non-test unanswerable questions x 3 runs, Steroid 0.4.4 only.
# Each phase gets its own proxy ledger (judge calls); the harness checks the study-2 cap (USD 250) before every question.
set -u
cd /Users/aaashish/Projects/steroidkit/steroid-recall-bench
PY=../steroid-recall-bench-data/venv-bench/bin/python
L=../steroid-recall-bench-data/ledgers
run_phase() {  # phase questions runs
  $PY -I phase0/openai_logging_proxy.py --ledger $L/$1.jsonl --port 8899 --tag $1 --cap-usd 10 &
  PROXY=$!
  for i in $(seq 1 20); do lsof -iTCP:8899 -sTCP:LISTEN >/dev/null 2>&1 && break; sleep 1; done
  $PY -m harness.pipeline run --phase $1 --units questions/s2_units.json --questions $2 --runs $3 --arms steroid --steroid-conc 3
  rc=$?
  kill $PROXY; wait $PROXY 2>/dev/null
  echo "=== phase $1 done rc=$rc at $(date +%T); study-2 spend: $($PY -I -c "import sys; sys.path.insert(0,'.'); from harness import common; print(common.study2_total())")"
  return $rc
}
run_phase s2dev questions/s2_dev.jsonl 1 || { echo "STOP: s2dev failed"; exit 5; }
run_phase s2neg questions/s2_neg21.jsonl 3 || { echo "STOP: s2neg failed"; exit 6; }
echo "=== STEP B COMPLETE at $(date +%T)"
