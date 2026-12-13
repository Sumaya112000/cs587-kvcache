import csv
import re
from pathlib import Path
from statistics import mean, median, stdev

LOGS = Path("logs")
NUM_REQUESTS = 150

print("Warmed client-observed inter-token latency (ITL)")
print("Three trials per configuration\n")

for config in range(8):
    workload = "fixed" if config < 4 else "mixed"
    concurrency = 8 if config % 4 < 2 else 16
    block = 16 if config % 2 == 0 else 32

    trial_medians = []

    for trial in range(3):
        task = config * 3 + trial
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
                raise ValueError(f"Configuration mismatch: {log}: {expected}")

        matches = re.findall(r"Saved (results/\S+\.csv)", content)
        if len(matches) != 1:
            raise ValueError(f"Expected one CSV: {log}")

        path = Path("results/perf_warmed") / Path(matches[0]).name

        with path.open(newline="") as f:
            rows = list(csv.DictReader(f))

        if len(rows) != NUM_REQUESTS:
            raise ValueError(f"Incorrect row count: {path}")

        if len({r["request"] for r in rows}) != NUM_REQUESTS:
            raise ValueError(f"Duplicate request IDs: {path}")

        values = []

        for row in rows:
            tokens = int(row["generated_tokens"])
            intervals = int(row["itl_intervals"])
            multi = int(row["multi_token_chunks"])
            itl = float(row["median_itl_ms"])

            if tokens < 2 or intervals != tokens - 1:
                raise ValueError(f"Invalid interval count: {path}")

            if multi != 0 or not (0 < itl < float("inf")):
                raise ValueError(f"Invalid ITL measurement: {path}")

            values.append(itl)

        trial_medians.append(median(values))

    print(f"{workload}, C{concurrency}, block {block}")
    print(f"  Trial medians: {[round(x, 3) for x in trial_medians]}")
    print(
        f"  Median ITL: {mean(trial_medians):.3f} "
        f"± {stdev(trial_medians):.3f} ms"
    )

print("\nPASSED: All 24 trials and 3600 requests validated.")
