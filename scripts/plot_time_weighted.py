import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

results = Path("results")
figures = results / "figures"
figures.mkdir(exist_ok=True)

content = (results / "time_weighted_comparison.txt").read_text()

pattern = re.compile(
    r"(fixed|mixed), concurrency (8|16), block (16|32): "
    r"unused slots/request = ([\d.]+) ± ([\d.]+), "
    r"wasted fraction = ([\d.]+)% ± ([\d.]+)%"
)

data = {}
for match in pattern.finditer(content):
    workload, concurrency, block = match.group(1, 2, 3)
    data[(workload, int(concurrency), int(block))] = [
        float(v) for v in match.group(4, 5, 6, 7)
    ]

if len(data) != 8:
    raise ValueError(f"Expected 8 configurations, found {len(data)}")

configs = [
    ("fixed", 8), ("fixed", 16),
    ("mixed", 8), ("mixed", 16)
]
labels = ["Fixed C8", "Fixed C16", "Mixed C8", "Mixed C16"]

def make_figure(mean_index, sd_index, ylabel, title, filename):
    x = list(range(4))
    width = 0.35
    fig, ax = plt.subplots(figsize=(9, 5))

    for block, offset in [(16, -width / 2), (32, width / 2)]:
        means = [data[(w, c, block)][mean_index] for w, c in configs]
        errors = [data[(w, c, block)][sd_index] for w, c in configs]
        ax.bar(
            [i + offset for i in x], means, width,
            yerr=errors, capsize=4, label=f"Block {block}"
        )

    ax.set_xticks(x, labels)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend()
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    fig.savefig(figures / filename, dpi=200)
    plt.close(fig)

make_figure(
    0, 1,
    "Mean unused slots per active request",
    "Time-weighted KV-cache fragmentation (mean ± SD)",
    "time_weighted_unused_slots.png"
)

make_figure(
    2, 3,
    "Wasted allocated slots (%)",
    "Time-weighted wasted-slot fraction (mean ± SD)",
    "time_weighted_wasted_fraction.png"
)

print("Time-weighted figures saved to", figures)
