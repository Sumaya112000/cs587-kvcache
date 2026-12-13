#!/bin/bash
# CS587 KV-Cache Experiments
# Model: Qwen/Qwen2.5-1.5B-Instruct
# GPU: NVIDIA L40S
# vLLM: 0.31.0
#
# Run commands individually from the project root.
# Do not execute this entire file at once.
# Cluster environment configuration: scripts/env.sh

# ==========================================
# 1. Final warmed performance experiments
# ==========================================
# 24 trials: throughput, TTFT, and ITL
sbatch scripts/run_warmed_array.sbatch

# ==========================================
# 2. Time-weighted fragmentation experiments
# ==========================================
# 24 trials: KV-cache allocation snapshots
sbatch scripts/run_time_weighted_array.sbatch

# ==========================================
# 3. Reduced-memory experiments
# ==========================================
# 12 trials: GPU memory utilization = 0.15
sbatch scripts/run_pressure_array.sbatch

# ==========================================
# 4. Generate performance figures
# ==========================================
# Run after experiment data has been collected.
python scripts/plot_results.py

# ==========================================
# 5. Performance analysis
# ==========================================

# TTFT and request latency
python scripts/analyze_ttft.py > results/warmed_ttft_comparison.txt

# Inter-token latency
python scripts/analyze_itl.py > results/warmed_itl_comparison.txt

# ==========================================
# 6. Time-weighted fragmentation analysis
# ==========================================

# Calculate fragmentation across 24 trials
python scripts/compare_time_weighted.py > results/time_weighted_comparison.txt

# Generate fragmentation figures
python scripts/plot_time_weighted.py
