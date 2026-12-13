import os
import sys
from concurrent.futures import ThreadPoolExecutor

import requests

MODEL = "Qwen/Qwen2.5-1.5B-Instruct"
URL = os.environ.get("VLLM_URL", "http://localhost:8000/v1/completions")

WORKLOAD = sys.argv[1]
CONCURRENCY = int(sys.argv[2])
OUTPUT_TOKENS = int(sys.argv[3])


def warmup_request(i):
    if WORKLOAD == "mixed":
        repeats = [5, 10, 20, 40][i % 4]
        max_tokens = [32, 64, 128, 256][i % 4]
    elif WORKLOAD == "pressure":
        repeats = [100, 150, 200, 250][i % 4]
        max_tokens = 512
    else:
        repeats = [10, 59, 109, 159][i % 4]
        max_tokens = OUTPUT_TOKENS

    prompt = ("Explain how computer memory works. " * repeats).strip()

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

    with requests.post(
        URL, json=payload, stream=True, timeout=180
    ) as response:
        response.raise_for_status()
        completed = False

        for line in response.iter_lines(chunk_size=1):
            if line.strip() == b"data: [DONE]":
                completed = True
                break

        if not completed:
            raise RuntimeError(f"Warmup request {i} did not finish")


def main():
    num_requests = CONCURRENCY * 2

    print(f"Starting warmup: {num_requests} requests", flush=True)

    with ThreadPoolExecutor(max_workers=CONCURRENCY) as pool:
        list(pool.map(warmup_request, range(num_requests)))

    print("Warmup completed successfully.", flush=True)


if __name__ == "__main__":
    main()
