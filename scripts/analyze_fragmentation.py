import csv
import sys
from statistics import mean

if len(sys.argv) < 2:
    print("Usage: python scripts/analyze_fragmentation.py <csv_file> [csv_file ...]")
    sys.exit(1)

for filename in sys.argv[1:]:
    with open(filename, newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print(f"No records found in {filename}")
        continue

    mean_unused = mean(int(r["unused_slots"]) for r in rows)
    total_unused = sum(int(r["unused_slots"]) for r in rows)
    total_allocated = sum(int(r["allocated_slots"]) for r in rows)

    print(f"\nFile: {filename}")
    print(f"Allocation records: {len(rows)}")
    print(f"Mean unused slots: {mean_unused:.2f}")
    print(f"Wasted-slot fraction: {100 * total_unused / total_allocated:.2f}%")
