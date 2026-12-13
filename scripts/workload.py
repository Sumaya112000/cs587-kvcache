import torch
import csv
import json
import sys
import time
from statistics import median
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

URL = os.environ.get(
    "VLLM_URL", "http://localhost:8000/v1/completions"
)
MODEL = "Qwen/Qwen2.5-1.5B-Instruct"

# Command-line arguments:
# python scripts/workload.py <block_size> <concurrency> <output_tokens>
BLOCK_SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 16
CONCURRENCY = int(sys.argv[2]) if len(sys.argv) > 2 else 8
OUTPUT_TOKENS = int(sys.argv[3]) if len(sys.argv) > 3 else 64
WORKLOAD = sys.argv[4] if len(sys.argv) > 4 else "fixed"
NUM_REQUESTS = int(sys.argv[5]) if len(sys.argv) > 5 else CONCURRENCY

def run_request(i):
    if WORKLOAD == "mixed":
        prompt_repeats = [5, 10, 20, 40][i % 4]
        max_tokens = [32, 64, 128, 256][i % 4]
    elif WORKLOAD == "pressure":
        prompt_repeats = [100, 150, 200, 250][i % 4]
        max_tokens = 512
    else:
        prompt_repeats = 10 + i
        max_tokens = OUTPUT_TOKENS

    prompt = ("Explain how computer memory works. " * prompt_repeats).strip()

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "max_tokens": max_tokens,
        "temperature": 0,
        "ignore_eos": True,
        "stream": True,
        "stream_options": {"include_usage": True},
        "return_token_ids": True,
        "stream_interval": 1,
    }

    start = time.perf_counter()
    first_token = None
    tokens = None
    token_arrival_times = []
    streamed_tokens = 0
    multi_token_chunks = 0

    with requests.post(
        URL, json=payload, stream=True, timeout=180
    ) as response:
        response.raise_for_status()

        for line in response.iter_lines(chunk_size=1):
            if not line.startswith(b"data: "):
                continue

            content = line[6:].strip()
            if content == b"[DONE]":
                break

            event = json.loads(content)

            if event.get("usage") is not None:
                tokens = event["usage"]["completion_tokens"]

            for choice in event.get("choices", []):
                token_ids = choice.get("token_ids")
                if token_ids is None:
                    raise RuntimeError(
                        f"Request {i}: missing token_ids in streaming response"
                    )

                if not token_ids:
                    continue

                arrival = time.perf_counter()
                streamed_tokens += len(token_ids)

                if len(token_ids) != 1:
                    multi_token_chunks += 1
                    continue

                if first_token is None:
                    first_token = arrival

                token_arrival_times.append(arrival)

    end = time.perf_counter()

    if tokens is None:
        raise RuntimeError(f"Request {i}: missing completion token usage")

    if multi_token_chunks:
        raise RuntimeError(
            f"Request {i}: {multi_token_chunks} chunks contained multiple tokens"
        )

    if streamed_tokens != tokens:
        raise RuntimeError(
            f"Request {i}: streamed {streamed_tokens} tokens, usage reports {tokens}"
        )

    if len(token_arrival_times) < 2:
        raise RuntimeError(f"Request {i}: insufficient tokens for ITL")

    intervals_ms = [
        (b - a) * 1000
        for a, b in zip(token_arrival_times, token_arrival_times[1:])
    ]

    return {
        "request": i,
        "ttft_seconds": round(first_token - start, 4),
        "latency_seconds": round(end - start, 4),
        "generated_tokens": tokens,
        "median_itl_ms": round(median(intervals_ms), 4),
        "itl_intervals": len(intervals_ms),
        "multi_token_chunks": multi_token_chunks,
    }

def main():
    start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        results = list(pool.map(run_request, range(NUM_REQUESTS)))

    elapsed = time.perf_counter() - start
    total_tokens = sum(r["generated_tokens"] for r in results)

    throughput = total_tokens / elapsed
    mean_ttft = sum(r["ttft_seconds"] for r in results) / len(results)
    mean_latency = (
        sum(r["latency_seconds"] for r in results) / len(results)
    )

    output_dir = (
        Path("results/perf_warmed")
        if os.environ.get("RUN_WARMUP") == "1"
        else Path("results")
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    gpu_name = torch.cuda.get_device_name(0).lower()

    if "h100" in gpu_name:
        gpu = "h100"
    elif "l40s" in gpu_name:
        gpu = "l40s"
    else:
        gpu = gpu_name.replace(" ", "_")

    memory_budget = os.environ.get("GPU_MEMORY_UTILIZATION")
    budget_label = f"_mem{memory_budget}" if memory_budget else ""

    filename = (
        f"{output_dir}/{gpu}_perf_{WORKLOAD}_block{BLOCK_SIZE}_"
        f"conc{CONCURRENCY}{budget_label}_{time.time_ns()}.csv"
    )

    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    print(f"Block size: {BLOCK_SIZE}")
    print(f"Workload: {WORKLOAD}")
    print(f"Requested number of requests: {NUM_REQUESTS}")
    print(f"Requests completed: {len(results)}")
    print(f"Generated tokens: {total_tokens}")
    print(f"Elapsed time: {elapsed:.2f} seconds")
    print(f"Output throughput: {throughput:.2f} tokens/s")
    print(f"Mean TTFT: {mean_ttft:.4f} seconds")
    print(f"Mean latency: {mean_latency:.4f} seconds")
    print(f"Saved {filename}")


if __name__ == "__main__":
    main()
