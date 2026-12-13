import csv
import re
from pathlib import Path
from statistics import mean, median, stdev

LOGS = Path("logs")
NUM_REQUESTS = 150


def percentile(values, p):
    values = sorted(values)
    position = (len(values) - 1) * p / 100
    lower = int(position)
    upper = min(lower + 1, len(values) - 1)
    return values[lower] + (values[upper] - values[lower]) * (position - lower)


def analyze_trial(task, workload, concurrency, block):
    job_id = "1511531" if task == 0 else "1511592" if task in (10, 16) else "1511535"
    log = LOGS / f"warmed-array-{job_id}_{task}.out"
    content = log.read_text()

    if "Experiment completed successfully." not in content:
        raise ValueError(f"Incomplete experiment: {log}")
    if f"Requests completed: {NUM_REQUESTS}" not in content:
        raise ValueError(f"Incorrect request count: {log}")

    for expected in (
        f"Workload: {workload}",
        f"Block size: {block}",
        f"Concurrency: {concurrency}",
    ):
        if expected not in content:
            raise ValueError(f"Configuration mismatch in {log}: {expected}")

    matches = re.findall(r"Saved (results/\S+\.csv)", content)
    if len(matches) != 1:
        raise ValueError(f"Expected one results CSV in {log}")

    csv_path = Path("results/perf_warmed") / Path(matches[0]).name

    with csv_path.open(newline="") as f:
        rows = list(csv.DictReader(f))

    if len(rows) != NUM_REQUESTS:
        raise ValueError(f"Expected {NUM_REQUESTS} rows in {csv_path}")
    if len({row["request"] for row in rows}) != NUM_REQUESTS:
        raise ValueError(f"Duplicate or missing request IDs: {csv_path}")

    ttft = [float(row["ttft_seconds"]) * 1000 for row in rows]
    latency = [float(row["latency_seconds"]) for row in rows]

    return median(ttft), percentile(ttft, 95), median(latency)


print("Performance: TTFT and request latency")
print("TTFT in milliseconds; request latency in seconds")
print("Three independent trials per configuration\n")

for workload_index, workload in enumerate(("fixed", "mixed")):
    for concurrency_index, concurrency in enumerate((8, 16)):
        for block_index, block in enumerate((16, 32)):
            config = workload_index * 4 + concurrency_index * 2 + block_index
            tasks = range(config * 3, config * 3 + 3)

            trials = [
                analyze_trial(task, workload, concurrency, block)
                for task in tasks
            ]

            medians = [trial[0] for trial in trials]
            p95s = [trial[1] for trial in trials]
            latencies = [trial[2] for trial in trials]

            print(f"{workload}, C{concurrency}, block {block}")
            print(f"  Median TTFT: {mean(medians):.2f} ± {stdev(medians):.2f} ms")
            print(f"  P95 TTFT:    {mean(p95s):.2f} ± {stdev(p95s):.2f} ms")
            print(f"  Median request latency: {mean(latencies):.3f} ± {stdev(latencies):.3f} s")

print("\nAll 24 trials validated and analyzed.")
