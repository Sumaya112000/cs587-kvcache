cases = [
    # block_size, tokens, expected_blocks, expected_unused
    (16, 1, 1, 15),
    (16, 15, 1, 1),
    (16, 16, 1, 0),
    (16, 17, 2, 15),
    (16, 32, 2, 0),
    (16, 33, 3, 15),
    (32, 16, 1, 16),
    (32, 31, 1, 1),
    (32, 32, 1, 0),
    (32, 33, 2, 31),
]

for block_size, tokens, expected_blocks, expected_unused in cases:
    blocks = (tokens + block_size - 1) // block_size
    unused = blocks * block_size - tokens

    assert blocks == expected_blocks
    assert unused == expected_unused

print(f"PASSED: {len(cases)} synthetic fragmentation examples")
