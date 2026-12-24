import argparse
import json
from pathlib import Path

from kvsim.engine import simulate
from kvsim.workload import workload

HORIZON = 600
BURST_START = 150
BURST_DURATION = 20
WINDOW = 25


def summary(result):
    early, final = result["snapshots"][-5], result["snapshots"][-1]
    followups = [
        row for row in result["requests"] if row["turn"] and early["time"] <= row["end"]
    ]
    private_blocks = sum(row["private_prompt"] for row in followups)
    return {
        "late_throughput": (final["completed"] - early["completed"]) / (4 * WINDOW),
        "late_backlog_change": final["unfinished"] - early["unfinished"],
        "unfinished": final["unfinished"],
        "late_private_recomputed_blocks": sum(row["private_recomputed"] for row in followups),
        "late_private_hit_fraction": (
            sum(row["private_hits"] for row in followups) / private_blocks if private_blocks else None
        ),
    }


def main():
    parser = argparse.ArgumentParser(description="Run the exploratory H1 recurrence grid")
    parser.add_argument("output", type=Path)
    parser.add_argument("--rate", type=float, default=0.45)
    parser.add_argument("--bursts", type=int, nargs="+", default=[0, 15, 30, 60])
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    rows = []
    for seed in range(5):
        for cluster in (1, 8):
            for count in args.bursts:
                burst = (BURST_START, BURST_DURATION, count) if count else None
                sessions = workload(seed, args.rate, HORIZON, shared=32, families=8,
                                    cluster=cluster, burst=burst)
                run = simulate(sessions, 800, HORIZON, window=WINDOW)
                run_id = f"{seed}-{cluster}-{count}"
                with (args.output / f"{run_id}.json").open("x") as handle:
                    json.dump(run, handle)
                rows.append(dict(seed=seed, cluster=cluster, burst_count=count,
                                 run=run_id, **summary(run)))
    manifest = {"kind": "exploratory simulation", "horizon": HORIZON, "capacity": 800,
                "rate": args.rate, "shared": 32, "families": 8, "window": WINDOW,
                "burst_start": BURST_START, "burst_duration": BURST_DURATION, "runs": rows}
    with (args.output / "manifest.json").open("x") as handle:
        json.dump(manifest, handle, indent=2)


if __name__ == "__main__":
    main()
