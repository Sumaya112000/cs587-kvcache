#!/bin/bash
#SBATCH --job-name=kvcache-pressure
#SBATCH --partition=l40s
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --array=0-11%2
#SBATCH --output=logs/pressure-array-%A_%a.out

set -euo pipefail

TASK_ID=$SLURM_ARRAY_TASK_ID

TRIAL=$((TASK_ID % 3 + 1))
CONFIG=$((TASK_ID / 3))

if (( CONFIG % 2 == 0 )); then
    BLOCK_SIZE=16
else
    BLOCK_SIZE=32
fi

if (( CONFIG / 2 == 0 )); then
    CONCURRENCY=16
else
    CONCURRENCY=32
fi

WORKLOAD=pressure
OUTPUT_TOKENS=512
NUM_REQUESTS=150
GPU_MEMORY_UTILIZATION=0.15
MEASURE_FRAGMENTATION=0

export BLOCK_SIZE CONCURRENCY WORKLOAD
export OUTPUT_TOKENS NUM_REQUESTS
export GPU_MEMORY_UTILIZATION MEASURE_FRAGMENTATION

echo "Pressure experiment"
echo "Trial: $TRIAL"
echo "Block size: $BLOCK_SIZE"
echo "Concurrency: $CONCURRENCY"
echo "Memory budget setting: $GPU_MEMORY_UTILIZATION"

exec bash scripts/run_experiment.sbatch
