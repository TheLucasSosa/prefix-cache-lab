"""Render the shareable figures from checked-in aggregate results."""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter

BLUE = "#2364aa"
ORANGE = "#c25224"


def admission(data):
    rows = data["scenarios"]
    y = np.arange(len(rows))
    fig, ax = plt.subplots(figsize=(7, 3.4), layout="constrained")
    for key, label, color, offset in (
        ("additive", "Versus additive reservations", BLUE, -0.13),
        ("count", "Versus tuned session-count cap", ORANGE, 0.13),
    ):
        points = np.array([row[key]["mean"] for row in rows])
        lower, upper = np.array([row[key]["interval"] for row in rows]).T
        ax.errorbar(points, y + offset, xerr=[points - lower, upper - points],
                    color=color, fmt="o", capsize=3, label=label)
    ax.axvline(0, color="0.45", linewidth=0.8)
    ax.set(yticks=y, yticklabels=[row["label"] for row in rows],
           xlabel="Change in completed sessions over the full run (%)",
           title="Union admission across overlap conditions\nCPU simulation, 20 paired seeds per condition")
    ax.invert_yaxis()
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.23), frameon=False, ncols=2)
    return fig


def recovery(data):
    rows = data["by_burst"]
    sizes = [row["burst"] for row in rows]
    fig, ax = plt.subplots(figsize=(6.6, 3.8), layout="constrained")
    for key, label, color in (
        ("spread", "Spread visits", ORANGE),
        ("clustered", "Clustered visits", BLUE),
    ):
        ax.plot(sizes, [row[key] / row["pairs"] for row in rows], marker="o", color=color, label=label)
    reduction = 100 * data["aggregate"]["difference"]
    low, high = [100 * value for value in data["aggregate"]["seed_bootstrap_interval"]]
    ax.set(title=f"Clustered visits reduced non-recovery by {reduction:.0f} pp\n"
                 f"CPU simulation, aggregate 95% paired interval {low:.0f}–{high:.0f} pp",
           xlabel="Additional sessions arriving over 60 s",
           ylabel="Runs unrecovered at 8,700 s",
           xticks=sizes, ylim=(0, 1))
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(loc="lower right", frameon=False)
    return fig


def trace(data):
    rows = data["references"]
    positions = np.arange(len(rows))
    means = 100 * np.array([row["permutation_mean"] for row in rows])
    lower, upper = 100 * np.array([row["permutation_reference_interval"] for row in rows]).T
    observed = 100 * rows[0]["observed"]
    fig, ax = plt.subplots(figsize=(6.8, 3.3), layout="constrained")
    ax.errorbar(means, positions, xerr=[means - lower, upper - means],
                fmt="o", capsize=4, color=BLUE, label="Shuffle mean and 95% reference interval")
    ax.axvline(observed, color=ORANGE, linestyle="--", label=f"Observed {observed:.2f}%")
    ax.set(title="Context peaks were underpredicted together in TraceLab\n1,760 adjacent start pairs within 300 s",
           yticks=positions, yticklabels=[row["label"] for row in rows],
           xlabel="Adjacent pairs with both peaks underpredicted (%)")
    ax.invert_yaxis()
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), frameon=False, ncols=2)
    return fig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1] / "figures"
    data = json.loads((source / "summary.json").read_text())
    output = args.output or source
    output.mkdir(parents=True, exist_ok=True)
    for name, render in (("admission", admission), ("recovery", recovery), ("trace", trace)):
        fig = render(data[name])
        fig.savefig(output / f"{name}.png", dpi=200)
        plt.close(fig)


if __name__ == "__main__":
    main()
