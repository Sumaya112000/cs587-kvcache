import torch
import csv
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

URL = "http://localhost:8000/v1/completions"
MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
CONCURRENCY = 8
OUTPUT_TOKENS = 64

# Specify the block size of the running vLLM server.
BLOCK_SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 16


def run_request(i):
    prompt = ("Explain how computer memory works. " * (10 + i)).strip()

    payload = {
        "model": MODEL,
        "prompt": prompt,
        "max_tokens": OUTPUT_TOKENS,
        "temperature": 0,
        "ignore_eos": True,
        "stream": True,
        "stream_options": {"include_usage": True},
    }

    start = time.perf_counter()
    first_token = None
    tokens = None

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
                if choice.get("text", "") and first_token is None:
                    first_token = time.perf_counter()

    end = time.perf_counter()

    if tokens is None:
        raise RuntimeError(
            f"Request {i}: vLLM did not return completion token usage"
        )

    if first_token is None:
        raise RuntimeError(
            f"Request {i}: no output tokens were received"
        )

    return {
        "request": i,
        "ttft_seconds": round(first_token - start, 4),
        "latency_seconds": round(end - start, 4),
        "generated_tokens": tokens,
    }


def main():
    start = time.perf_counter()

    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        results = list(pool.map(run_request, range(CONCURRENCY)))

    elapsed = time.perf_counter() - start
    total_tokens = sum(r["generated_tokens"] for r in results)

    throughput = total_tokens / elapsed
    mean_ttft = sum(r["ttft_seconds"] for r in results) / len(results)
    mean_latency = (
        sum(r["latency_seconds"] for r in results) / len(results)
    )

    Path("results").mkdir(exist_ok=True)

    gpu_name = torch.cuda.get_device_name(0).lower()

    if "h100" in gpu_name:
        gpu = "h100"
    elif "l40s" in gpu_name:
        gpu = "l40s"
    else:
        gpu = gpu_name.replace(" ", "_")

    filename = (
        f"results/{gpu}_perf_block{BLOCK_SIZE}_conc{CONCURRENCY}_"
        f"{time.time_ns()}.csv"
    )

    with open(filename, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0].keys())
        writer.writeheader()
        writer.writerows(results)

    print(f"Block size: {BLOCK_SIZE}")
    print(f"Requests completed: {len(results)}")
    print(f"Generated tokens: {total_tokens}")
    print(f"Elapsed time: {elapsed:.2f} seconds")
    print(f"Output throughput: {throughput:.2f} tokens/s")
    print(f"Mean TTFT: {mean_ttft:.4f} seconds")
    print(f"Mean latency: {mean_latency:.4f} seconds")
    print(f"Saved {filename}")


if __name__ == "__main__":
    main()
