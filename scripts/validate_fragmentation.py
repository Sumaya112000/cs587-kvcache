import argparse
import csv
from pathlib import Path

parser = argparse.ArgumentParser(
    description="Validate KV-cache fragmentation measurements."
)
parser.add_argument("filename", type=Path)
args = parser.parse_args()

with args.filename.open(newline="") as f:
    rows = list(csv.DictReader(f))

if not rows:
    raise SystemExit("ERROR: No allocation records found.")

invalid = [
    r for r in rows
    if int(r["allocated_slots"]) - int(r["scheduled_tokens"])
       != int(r["unused_slots"])
    or not 0 <= int(r["unused_slots"]) < int(r["block_size"])
    or int(r["allocated_blocks"]) * int(r["block_size"])
       != int(r["allocated_slots"])
]

print(f"File: {args.filename}")
print(f"Total allocation records: {len(rows)}")
print(f"Invalid records: {len(invalid)}")
print(f"Unique requests: {len(set(r['request_id'] for r in rows))}")

if invalid:
    raise SystemExit("FAILED: Invalid allocation records detected.")

print("Validation: PASSED")

