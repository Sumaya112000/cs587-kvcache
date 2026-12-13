#!/bin/bash
#SBATCH --job-name=kvcache
#SBATCH --partition=l40s
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=32G
#SBATCH --time=01:00:00
#SBATCH --output=logs/%x-%j.out

set -euo pipefail

cd "$HOME/cs587-kvcache"
source scripts/env.sh

# Experiment parameters (defaults).
BLOCK_SIZE=${BLOCK_SIZE:-16}
CONCURRENCY=${CONCURRENCY:-8}
OUTPUT_TOKENS=${OUTPUT_TOKENS:-64}
WORKLOAD=${WORKLOAD:-fixed}
NUM_REQUESTS=${NUM_REQUESTS:-150}

# Use a job-specific port to avoid conflicts
# when multiple jobs run on the same node.
PORT=$((20000 + SLURM_JOB_ID % 40000))

echo "Job: $SLURM_JOB_ID"
echo "Node: $(hostname)"
echo "GPU: $(nvidia-smi --query-gpu=name --format=csv,noheader)"
echo "Block size: $BLOCK_SIZE"
echo "Concurrency: $CONCURRENCY"
echo "Output tokens: $OUTPUT_TOKENS"
echo "Workload: $WORKLOAD"
echo "Port: $PORT"
echo "Number of requests: $NUM_REQUESTS"

# Disable fragmentation logging for performance measurements.
if [[ "${MEASURE_FRAGMENTATION:-0}" == "1" ]]; then
    export KV_FRAGMENTATION_CSV="results/fragmentation_block${BLOCK_SIZE}_${WORKLOAD}_conc${CONCURRENCY}_${SLURM_JOB_ID}.csv"
else
    unset KV_FRAGMENTATION_CSV
fi


# CS587: time-weighted KV-cache measurements.
if [[ "${MEASURE_TIME_WEIGHTED:-0}" == "1" ]]; then
    export KV_TIME_SNAPSHOT_CSV="results/time_snapshots_block${BLOCK_SIZE}_${WORKLOAD}_conc${CONCURRENCY}_${SLURM_JOB_ID}.csv"
else
    unset KV_TIME_SNAPSHOT_CSV
fi

# Stop the server when the experiment finishes or fails.
SERVER_PID=""

cleanup() {
    if [[ -n "$SERVER_PID" ]]; then
        kill "$SERVER_PID" 2>/dev/null || true
        wait "$SERVER_PID" 2>/dev/null || true
    fi
}

trap cleanup EXIT

# Start vLLM.
python -m vllm.entrypoints.cli.main serve Qwen/Qwen2.5-1.5B-Instruct \
    --block-size "$BLOCK_SIZE" \
    --no-enable-prefix-caching \
    --gpu-memory-utilization "${GPU_MEMORY_UTILIZATION:-0.75}" \
    --max-model-len 4096 \
    --port "$PORT" &

SERVER_PID=$!

# Wait for the server to become ready.
READY=0

for i in $(seq 1 120); do
    if curl -fsS "http://localhost:$PORT/health" >/dev/null 2>&1; then
        READY=1
        break
    fi

    if ! kill -0 "$SERVER_PID" 2>/dev/null; then
        echo "vLLM server exited before becoming ready."
        exit 1
    fi

    sleep 5
done

if [[ "$READY" -ne 1 ]]; then
    echo "Server did not become ready."
    exit 1
fi

echo "Server ready. Running benchmark..."

export VLLM_URL="http://localhost:$PORT/v1/completions"

# Warm up the server before collecting performance measurements.
if [[ "${RUN_WARMUP:-0}" == "1" ]]; then
    if [[ "${MEASURE_FRAGMENTATION:-0}" == "1" || "${MEASURE_TIME_WEIGHTED:-0}" == "1" ]]; then
        echo "ERROR: Disable fragmentation instrumentation during warmup."
        exit 1
    fi

    echo "Starting warmup..."
    python scripts/warmup.py "$WORKLOAD" "$CONCURRENCY" "$OUTPUT_TOKENS"
fi

echo "Server ready. Running benchmark..."

# Run the selected experiment.
python scripts/workload.py \
    "$BLOCK_SIZE" \
    "$CONCURRENCY" \
    "$OUTPUT_TOKENS" \
    "$WORKLOAD" \
    "$NUM_REQUESTS"

echo "Experiment completed successfully."
