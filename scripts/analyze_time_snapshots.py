
import argparse
import csv
from pathlib import Path

parser = argparse.ArgumentParser(
    description="Validate and analyze time-weighted KV-cache fragmentation."
)
parser.add_argument("files", nargs="+", type=Path)
args = parser.parse_args()

for path in args.files:
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))

    if len(rows) < 2:
        raise SystemExit(f"ERROR: Not enough snapshots in {path}")

    errors = []

    for i, row in enumerate(rows):
        values = {key: int(value) for key, value in row.items()}

        if values["allocated_blocks"] * values["block_size"] != values["allocated_slots"]:
            errors.append((i, "incorrect allocated slots"))

        if values["allocated_slots"] - values["computed_tokens"] != values["unused_slots"]:
            errors.append((i, "incorrect unused slots"))

        if values["unused_slots"] < 0:
            errors.append((i, "negative unused slots"))

        if values["active_requests"] < 0:
            errors.append((i, "negative active requests"))

        if values["unused_slots"] > values["active_requests"] * values["block_size"]:
            errors.append((i, "invalid fragmentation bound"))

        if i > 0 and values["timestamp_ns"] <= int(rows[i - 1]["timestamp_ns"]):
            errors.append((i, "non-increasing timestamp"))

    print(f"\nFile: {path}")
    print(f"Snapshots: {len(rows)}")
    print(f"Active snapshots: {sum(int(r['active_requests']) > 0 for r in rows)}")
    print(f"Validation errors: {len(errors)}")

    if errors:
        print(f"First errors: {errors[:5]}")
        raise SystemExit("Validation: FAILED")

    print("Validation: PASSED")

    request_seconds = 0.0
    allocated_slot_seconds = 0.0
    unused_slot_seconds = 0.0
    active_seconds = 0.0

    for current, following in zip(rows, rows[1:]):
        dt = (
            int(following["timestamp_ns"]) -
            int(current["timestamp_ns"])
        ) / 1e9

        active = int(current["active_requests"])

        if active == 0:
            continue

        active_seconds += dt
        request_seconds += active * dt
        allocated_slot_seconds += int(current["allocated_slots"]) * dt
        unused_slot_seconds += int(current["unused_slots"]) * dt

    if request_seconds <= 0 or allocated_slot_seconds <= 0:
        raise SystemExit("ERROR: No valid active observation intervals.")

    mean_unused = unused_slot_seconds / request_seconds
    wasted_fraction = 100 * unused_slot_seconds / allocated_slot_seconds

    print(f"Active observation time: {active_seconds:.3f} seconds")
    print(f"Time-weighted mean unused slots/request: {mean_unused:.3f}")
    print(f"Time-weighted wasted-slot fraction: {wasted_fraction:.3f}%")
