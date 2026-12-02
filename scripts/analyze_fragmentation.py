
import csv
from statistics import mean

files = [
    ("L40S - 16 tokens", "results/l40s_fragmentation_block16_run1.csv"),
    ("L40S - 32 tokens", "results/l40s_fragmentation_block32_run1.csv"),
]

for label, filename in files:
    with open(filename, newline="") as f:
        rows = list(csv.DictReader(f))

    mean_unused = mean(int(r["unused_slots"]) for r in rows)
    total_unused = sum(int(r["unused_slots"]) for r in rows)
    total_allocated = sum(int(r["allocated_slots"]) for r in rows)

    print(f"\n{label}")
    print(f"Allocation records: {len(rows)}")
    print(f"Mean unused slots: {mean_unused:.2f}")
    print(f"Wasted-slot fraction: {100 * total_unused / total_allocated:.2f}%")
