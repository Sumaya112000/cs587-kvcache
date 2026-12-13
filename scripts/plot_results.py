
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

RESULTS = Path("results")
FIGURES = RESULTS / "figures"
LOGS = Path("logs")

FIGURES.mkdir(parents=True, exist_ok=True)


def fragmentation_fraction(workload, concurrency, block_size):
    path = RESULTS / f"fragmentation_comparison_{workload}_conc{concurrency}.txt"
    content = path.read_text()

    for section in content.split("\n\n"):
        if f"fragmentation_block{block_size}_{workload}_conc{concurrency}_" in section:
            match = re.search(r"Wasted-slot fraction:\s*([\d.]+)%", section)
            if match:
                return float(match.group(1))

    raise ValueError(f"Missing fragmentation result: {path}, block {block_size}")


def pressure_throughput(task_id):
    path = LOGS / f"pressure-array-1510686_{task_id}.out"
    content = path.read_text()

    if "Experiment completed successfully." not in content:
        raise ValueError(f"Incomplete experiment: {path}")

    if "Requests completed: 150" not in content:
        raise ValueError(f"Unexpected request count: {path}")

    match = re.search(r"Output throughput:\s*([\d.]+)", content)
    if not match:
        raise ValueError(f"Missing throughput: {path}")

    return float(match.group(1))

from statistics import mean, stdev


def plot_baseline():
    configurations = [
        ("Fixed C8", [0, 1, 2], [3, 4, 5]),
        ("Fixed C16", [6, 7, 8], [9, 10, 11]),
        ("Mixed C8", [12, 13, 14], [15, 16, 17]),
        ("Mixed C16", [18, 19, 20], [21, 22, 23]),
    ]

    def read_throughput(task):
        job = "1511531" if task == 0 else "1511592" if task in (10, 16) else "1511535"
        path = LOGS / f"warmed-array-{job}_{task}.out"
        content = path.read_text()

        if "Experiment completed successfully." not in content:
            raise ValueError(f"Incomplete experiment: {path}")
        if "Requests completed: 150" not in content:
            raise ValueError(f"Unexpected request count: {path}")

        match = re.search(r"Output throughput:\s*([\d.]+)", content)
        if not match:
            raise ValueError(f"Missing throughput: {path}")
        return float(match.group(1))

    labels = []
    means16, means32 = [], []
    std16, std32 = [], []

    for label, tasks16, tasks32 in configurations:
        a = [read_throughput(i) for i in tasks16]
        b = [read_throughput(i) for i in tasks32]

        labels.append(label)
        means16.append(mean(a))
        means32.append(mean(b))
        std16.append(stdev(a))
        std32.append(stdev(b))

        print(
            f"{label}: Block 16 = {mean(a):.2f} ± {stdev(a):.2f}, "
            f"Block 32 = {mean(b):.2f} ± {stdev(b):.2f} tokens/s"
        )

    x = range(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(9, 5))

    ax.bar(
        [i - width / 2 for i in x], means16, width,
        yerr=std16, capsize=4, label="Block 16"
    )
    ax.bar(
        [i + width / 2 for i in x], means32, width,
        yerr=std32, capsize=4, label="Block 32"
    )

    ax.set_xticks(list(x), labels)
    ax.set_ylabel("Output throughput (tokens/s)")
    ax.set_title("Inference throughput (mean ± SD, 3 warmed trials)")
    ax.legend()
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()

    fig.savefig(FIGURES / "baseline_throughput.png", dpi=200)
    plt.close(fig)


def plot_fragmentation():
    labels = ["Fixed\nC8", "Fixed\nC16", "Mixed\nC8", "Mixed\nC16"]
    configs = [("fixed", 8), ("fixed", 16), ("mixed", 8), ("mixed", 16)]

    values16 = [fragmentation_fraction(w, c, 16) for w, c in configs]
    values32 = [fragmentation_fraction(w, c, 32) for w, c in configs]

    positions = range(len(labels))
    width = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))

    ax.bar([x - width / 2 for x in positions], values16, width, label="Block 16")
    ax.bar([x + width / 2 for x in positions], values32, width, label="Block 32")

    ax.set_xticks(list(positions), labels)
    ax.set_ylabel("Wasted KV-cache slots (%)")
    ax.set_title("KV-cache internal fragmentation")
    ax.legend()
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()

    fig.savefig(FIGURES / "fragmentation_comparison.png", dpi=200)
    plt.close(fig)


def plot_pressure():
    # Each configuration has three consecutive Slurm array tasks.
    groups = [
        (16, 16, [0, 1, 2]),
        (32, 16, [3, 4, 5]),
        (16, 32, [6, 7, 8]),
        (32, 32, [9, 10, 11]),
    ]

    averages = {}
    for block, concurrency, tasks in groups:
        samples = [pressure_throughput(task) for task in tasks]
        averages[(block, concurrency)] = sum(samples) / len(samples)

    positions = [0, 1]
    width = 0.35

    fig, ax = plt.subplots(figsize=(7, 5))

    ax.bar(
        [x - width / 2 for x in positions],
        [averages[(16, c)] for c in [16, 32]],
        width,
        label="Block 16",
    )
    ax.bar(
        [x + width / 2 for x in positions],
        [averages[(32, c)] for c in [16, 32]],
        width,
        label="Block 32",
    )

    ax.set_xticks(positions, ["Concurrency 16", "Concurrency 32"])
    ax.set_ylabel("Output throughput (tokens/s)")
    ax.set_title("Throughput with reduced GPU memory budget (0.15)")
    ax.set_ylim(0, 3700)
    ax.legend()
    ax.grid(axis="y", alpha=0.2)
    fig.tight_layout()

    fig.savefig(FIGURES / "pressure_throughput.png", dpi=200)
    plt.close(fig)

    for (block, concurrency), value in sorted(averages.items()):
        print(f"Block {block}, concurrency {concurrency}: {value:.2f} tokens/s")


plot_fragmentation()
plot_pressure()
plot_baseline()
print(f"Figures saved to {FIGURES}/")
