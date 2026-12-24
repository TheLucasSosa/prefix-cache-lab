import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description="Plot simulated session backlog")
    parser.add_argument("output", type=Path)
    parser.add_argument("runs", nargs="+", type=Path)
    args = parser.parse_args()
    fig, ax = plt.subplots()
    for path in args.runs:
        run = json.loads(path.read_text())
        if "snapshots" in run:
            rows, time, count = run["snapshots"], "time", "unfinished"
        else:
            rows, time, count = run["windows"], "t_end", "in_system_end"
        ax.step([row[time] for row in rows], [row[count] for row in rows],
                where="post", label=path.stem)
    ax.set(xlabel="Simulated time", ylabel="Unfinished sessions")
    ax.legend()
    fig.tight_layout()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output)


if __name__ == "__main__":
    main()
