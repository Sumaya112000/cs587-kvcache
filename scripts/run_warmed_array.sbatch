#!/bin/bash
#SBATCH --job-name=kvcache
#SBATCH --partition=l40s
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --array=0-23
#SBATCH --output=logs/warmed-array-%A_%a.out

set -euo pipefail

TASK_ID=$SLURM_ARRAY_TASK_ID

TRIAL=$((TASK_ID % 3 + 1))
CONFIG=$((TASK_ID / 3))

if (( CONFIG < 4 )); then
    WORKLOAD=fixed
else
    WORKLOAD=mixed
fi

if (( CONFIG % 4 < 2 )); then
    CONCURRENCY=8
else
    CONCURRENCY=16
fi

if (( CONFIG % 2 == 0 )); then
    BLOCK_SIZE=16
else
    BLOCK_SIZE=32
fi

OUTPUT_TOKENS=64
NUM_REQUESTS=150
GPU_MEMORY_UTILIZATION=0.75

MEASURE_FRAGMENTATION=0
MEASURE_TIME_WEIGHTED=0

RUN_WARMUP=1

export RUN_WARMUP
export BLOCK_SIZE CONCURRENCY WORKLOAD
export OUTPUT_TOKENS NUM_REQUESTS
export GPU_MEMORY_UTILIZATION
export MEASURE_FRAGMENTATION MEASURE_TIME_WEIGHTED

echo "Time-weighted fragmentation experiment"
echo "Trial: $TRIAL"
echo "Workload: $WORKLOAD"
echo "Block size: $BLOCK_SIZE"
echo "Concurrency: $CONCURRENCY"

exec bash scripts/run_experiment.sbatch
