import csv
from pathlib import Path

files = sorted(Path("results").glob("fragmentation_block*.csv"))

if not files:
    raise SystemExit("ERROR: No fragmentation CSVs found.")

total = 0
mismatches = []

for path in files:
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))

    for row in rows:
        block_size = int(row["block_size"])
        tokens = int(row["scheduled_tokens"])
        actual = int(row["allocated_blocks"])
        expected = (tokens + block_size - 1) // block_size

        total += 1

        if actual != expected:
            mismatches.append((
                path.name,
                row["request_id"],
                tokens,
                expected,
                actual,
            ))

print(f"Files checked: {len(files)}")
print(f"Allocation records checked: {total}")
print(f"Block-count mismatches: {len(mismatches)}")

for mismatch in mismatches[:10]:
    print("Mismatch:", mismatch)

if not mismatches:
    print("PASSED: All observed block counts match the fixed-block model.")
else:
    print("REVIEW: Investigate differences before drawing conclusions.")
