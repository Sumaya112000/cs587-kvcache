#!/bin/bash
# CS587 KV-cache project environment
# vLLM 0.31.0 | CUDA 12.9 | Python 3.12

# Load Easley modules
module load python
module load cuda/12.9.0-rir3

# Project directory (works regardless of current directory)
export KVCACHE_PROJECT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Make the virtual environment's executables available
export VIRTUAL_ENV="$KVCACHE_PROJECT/.venv"
export PATH="$VIRTUAL_ENV/bin:$PATH"

# Point CUDA-dependent tools to the loaded toolkit
export CUDA_HOME="$(dirname "$(dirname "$(command -v nvcc)")")"

# Keep compilation and temporary files out of the project directory
export TMPDIR="${SLURM_TMPDIR:-/tmp}"

echo "CS587 KV-cache environment loaded"
echo "Project: $KVCACHE_PROJECT"
echo "Python: $(python --version)"
echo "CUDA_HOME: $CUDA_HOME"
echo "nvcc: $(nvcc --version | grep release)"
echo "GPU: $(nvidia-smi --query-gpu=name --format=csv,noheader)"
