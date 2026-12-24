import argparse
import json
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path
from platform import platform, python_version

import numpy as np

from .engine import Costs, simulate
from .workload import workload


def main():
    parser = argparse.ArgumentParser(description="Run a CPU KV-cache simulation")
    parser.add_argument("config", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    config = json.loads(args.config.read_text())
    horizon = config["horizon"]
    sessions = workload(horizon=horizon, **config["workload"])
    costs = Costs(**config.get("costs", {}))
    output = simulate(sessions, horizon=horizon, costs=costs, **config["engine"])
    done = output["sessions"]
    requests = output["requests"]
    final = output["snapshots"][-1]
    summary = {
        "sessions_per_time": final["completed"] / horizon,
        "unfinished": final["unfinished"],
        "outside_gate": final["outside_gate"],
        "token_hit_fraction": (
            sum(row["hits"] for row in requests) / sum(row["prompt"] for row in requests)
            if requests else None
        ),
        "private_recomputed_blocks": sum(row["private_recomputed"] for row in requests),
        "completed_session_latency_p95_p99": quantiles(done, "latency"),
        "completed_request_ttft_p95_p99": quantiles(requests, "ttft"),
    }
    output.update(kind="simulation", config=config, costs=asdict(costs), summary=summary,
                  environment={"python": python_version(), "platform": platform(),
                               "numpy": version("numpy"), "simpy": version("simpy")})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x") as handle:
        json.dump(output, handle, allow_nan=False)
    print(json.dumps(summary, indent=2))


def quantiles(rows, field):
    return np.percentile([row[field] for row in rows], [95, 99]).tolist() if rows else None


if __name__ == "__main__":
    main()
