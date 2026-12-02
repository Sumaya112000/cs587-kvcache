# KV-Cache Block Size and Internal Fragmentation in LLM Inference

## Project Overview

This project investigates how KV-cache block size affects memory fragmentation and inference performance in large language models (LLMs). During inference, the KV cache stores previously computed keys and values to avoid recomputing them for every generated token. Frameworks such as vLLM manage this memory using fixed-size blocks, which can lead to internal fragmentation when blocks are not fully utilized.

The goal of this project is to understand the trade-off between memory efficiency and performance when changing the KV-cache block size. Smaller blocks may reduce wasted memory, but they may also introduce additional management overhead that affects inference performance.

Using vLLM 0.31.0 and the Qwen2.5-1.5B-Instruct model on a single NVIDIA GPU, we measure unused KV-cache slots, output throughput, and inference latency under different block-size configurations.

The project focuses on determining whether reducing KV-cache block size can improve memory utilization without significantly affecting inference performance.
