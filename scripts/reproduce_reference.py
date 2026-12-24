import argparse
from datetime import date
import json
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path
from platform import platform, python_version

from kvsim.engine import Costs, simulate
from kvsim.workload import Session

REVISION = "8c5f5c7fbfcc2dc28caab9967c435c966eed1704"


def encode(value):
    if isinstance(value, date):
        return value.isoformat()
    return value.item()


def summarize_local(result, horizon):
    rows = [
        row for row in result["requests"]
        if row["turn"] and row["end"] >= horizon - 3000
    ]
    final = result["snapshots"][-1]
    earlier = next(row for row in result["snapshots"] if row["time"] >= horizon - 3000)
    return {
        "followup_with_any_hit_last_3000": sum(row["hits"] > 0 for row in rows) / len(rows)
        if rows else None,
        "completed": final["completed"],
        "unfinished": final["unfinished"],
        "outside_gate": final["outside_gate"],
        "unfinished_change_late": final["unfinished"] - earlier["unfinished"],
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("checkout", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seeds", type=int, nargs="+", default=[0])
    parser.add_argument("--loads", type=float, nargs="+", default=[1.65])
    args = parser.parse_args()
    checkout = args.checkout.resolve()
    revision = subprocess.check_output(["git", "-C", checkout, "rev-parse", "HEAD"], text=True).strip()
    if revision != REVISION:
        parser.error(f"expected upstream revision {REVISION}")
    sys.path[:0] = [str(checkout / path) for path in ("src", "reproduce/analysis/regime/scripts")]
    import drive
    from prefixmeta.workload import WorkloadParams

    drive.REPO = checkout
    args.output.mkdir(parents=True, exist_ok=True)
    upstream_config = drive.load_cfg(300000)
    workload = WorkloadParams.from_dict(upstream_config["workload"])
    horizon = 8700
    reference_rate = 0.071534
    cases = {"control": (None, None), "burst": (None, (200, 1200, 60)),
             "capped": (20, (200, 1200, 60))}
    summary = {}
    for load in args.loads:
        arrivals = [(0, load * reference_rate)]
        for seed in args.seeds:
            for name, (cap, burst) in cases.items():
                key = f"{load:g}-s{seed}-{name}"
                upstream = drive.run(300000, pieces=arrivals, seed=seed, horizon_s=horizon,
                                     cap=cap, burst=burst)
                specs = drive.build_sessions(workload, seed, horizon, pieces=arrivals, burst=burst)
                sessions = [
                    Session(i, float(arrival), (), 40, 13, tuple(map(float, specs.tools_of(i))), 809, 2)
                    for i, arrival in enumerate(specs.arrival)
                ]
                local = simulate(sessions, 6000, horizon, "count" if cap else "open", cap,
                                 costs=Costs(fixed=0.246928, prefill=0.00334385, decode=0.000001),
                                 window=100)
                for model, result in (("upstream", upstream), ("local", local)):
                    with (args.output / f"{key}-{model}.json").open("x") as handle:
                        json.dump(result, handle, default=encode)
                first_window, last_window = upstream["windows"][-31], upstream["windows"][-1]
                summary[key] = {
                    "load": load, "seed": seed, "arm": name,
                    "upstream": upstream["run_call"] | {
                        "completed": sum(row["sessions_done"] for row in upstream["windows"]),
                        "unfinished": last_window["in_system_end"],
                        "unfinished_change_late": last_window["in_system_end"] - first_window["in_system_end"],
                        "final_window_queue_mean": last_window["backlog_mean"],
                    },
                    "local": summarize_local(local, horizon),
                }
    manifest = {
        "upstream_revision": revision, "upstream_config": upstream_config,
        "seeds": args.seeds, "loads": args.loads, "reference_rate": reference_rate,
        "horizon": horizon, "cases": cases,
        "python": python_version(), "platform": platform(),
        "dependencies": {name: version(name) for name in ("numpy", "simpy", "PyYAML", "scipy", "pandas")},
        "summary": summary,
    }
    with (args.output / "manifest.json").open("x") as handle:
        json.dump(manifest, handle, indent=2, default=encode)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
