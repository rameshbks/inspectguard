#!/usr/bin/env bash
# Run a batch of experiments sequentially: batch.sh "<scenarios>" "<seeds>" [duration]
cd "$(dirname "$0")/.."
for seed in $2; do for s in $1; do
  python3 injector/run_experiment.py --scenario "$s" --seed "$seed" --duration "${3:-220}" --warmup 40 --out runs 2>>runs/batch_errors.log || echo "FAILED $s $seed"
done; done
