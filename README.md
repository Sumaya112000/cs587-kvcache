# KV-Cache Block Size and Internal Fragmentation in LLM Inference

## Project Overview

This project investigates how KV-cache block size affects memory fragmentation and inference performance in large language models (LLMs). During inference, the KV cache stores previously computed keys and values to avoid recomputing them for every generated token. Frameworks such as vLLM manage this memory using fixed-size blocks, which can lead to internal fragmentation when blocks are not fully utilized.

The goal of this project is to understand the trade-off between memory efficiency and performance when changing the KV-cache block size. Smaller blocks may reduce wasted memory, but they may also introduce additional management overhead that affects inference performance.

Using vLLM 0.31.0 and the Qwen2.5-1.5B-Instruct model on a single NVIDIA GPU, I measured unused KV-cache slots, output throughput, and inference latency under different block-size configurations.

The project focuses on determining whether reducing KV-cache block size can improve memory utilization without significantly affecting inference performance.

## Experimental Setup

Experiments were conducted on the University of New Mexico's Easley HPC cluster using a single NVIDIA L40S GPU, vLLM 0.31.0, and the Qwen2.5-1.5B-Instruct model.

I compared KV-cache block sizes of 16 and 32 tokens using fixed- and mixed-length workloads at concurrency levels of 8 and 16. Each configuration was tested three times with 150 measured requests per trial.

The final performance experiments included warmup requests, while fragmentation measurements were collected separately. I also tested a reduced GPU memory budget at concurrency levels of 16 and 32.

## Reproducing the Experiments

The cluster environment configuration is documented in `scripts/env.sh`.

The vLLM instrumentation changes are saved in `instrumentation/` as patches for `kv_cache_manager.py` and `scheduler.py`.

The experiment and analysis commands are documented in **`scripts/experiment_commands.sh`**. Run the commands individually from the project root after setting up the environment and applying the instrumentation patches.

## Repository Structure

- `instrumentation/` — vLLM instrumentation patches.
- `scripts/` — Experiment, analysis, validation, and plotting scripts.
- `results/perf_warmed/` — Final warmed performance data.
- `results/` — Fragmentation data, reduced-memory experiments, and analysis summaries.
- `results/figures/` — Figures used in the report.
- `logs/` — Final experiment logs.

## Results

Reducing KV-cache block size from 32 to 16 tokens decreased the time-weighted wasted-slot fraction by approximately **50%**, while retaining at least **99.49%** of the throughput achieved with 32-token blocks. TTFT and ITL remained similar across the tested configurations.
