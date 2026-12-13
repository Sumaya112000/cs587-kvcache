import csv
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean, stdev

RESULTS = Path("results")
PILOT_JOBS = {"1511142", "1511165"}

pattern = re.compile(
    r"time_snapshots_block(16|32)_(fixed|mixed)_conc(8|16)_(\d+)\.csv"
)

groups = defaultdict(list)

for path in sorted(RESULTS.glob("time_snapshots_block*.csv")):
    match = pattern.fullmatch(path.name)

    if not match:
        continue

    block, workload, concurrency, job_id = match.groups()

    # Exclude the two 32-request validation pilots.
    if job_id in PILOT_JOBS:
        continue

    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))

    request_seconds = 0.0
    unused_slot_seconds = 0.0
    allocated_slot_seconds = 0.0

    for current, following in zip(rows, rows[1:]):
        dt = (
            int(following["timestamp_ns"])
            - int(current["timestamp_ns"])
        ) / 1e9

        if dt <= 0:
            raise ValueError(f"Invalid timestamps: {path}")

        active = int(current["active_requests"])

        if active == 0:
            continue

        request_seconds += active * dt
        unused_slot_seconds += int(current["unused_slots"]) * dt
        allocated_slot_seconds += int(current["allocated_slots"]) * dt

    if request_seconds <= 0 or allocated_slot_seconds <= 0:
        raise ValueError(f"No valid active measurements: {path}")

    key = (workload, int(concurrency), int(block))

    groups[key].append((
        unused_slot_seconds / request_seconds,
        100 * unused_slot_seconds / allocated_slot_seconds,
    ))

print("Time-weighted KV-cache fragmentation")
print("Three independent trials per configuration\n")

for workload in ("fixed", "mixed"):
    for concurrency in (8, 16):
        fractions = {}

        for block in (16, 32):
            key = (workload, concurrency, block)
            values = groups[key]

            if len(values) != 3:
                raise ValueError(
                    f"Expected 3 trials for {key}, found {len(values)}"
                )

            unused = [v[0] for v in values]
            wasted = [v[1] for v in values]

            fractions[block] = mean(wasted)

            print(
                f"{workload}, concurrency {concurrency}, block {block}: "
                f"unused slots/request = {mean(unused):.3f} "
                f"± {stdev(unused):.3f}, "
                f"wasted fraction = {mean(wasted):.3f}% "
                f"± {stdev(wasted):.3f}%"
            )

        reduction = (
            (fractions[32] - fractions[16])
            / fractions[32] * 100
        )

        print(f"Fragmentation reduction: {reduction:.2f}%\n")

print("All 24 full experiments accounted for.")
