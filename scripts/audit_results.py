"""Recompute selected results from the compact evidence bundle."""
import csv
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def read_csv(name):
    with (ROOT / "evidence" / name).open(newline="") as handle:
        return list(csv.DictReader(handle))


def interval(values, seed):
    values = np.asarray(values, dtype=float)
    rng = np.random.default_rng(seed)
    samples = rng.choice(values, size=(10000, len(values))).mean(axis=1)
    return np.percentile(samples, [2.5, 97.5]).tolist()


def audit_admission(figures):
    rows = read_csv("admission.csv")
    by_key = {(row["scenario"], int(row["seed"]), row["mode"]): row for row in rows}
    if len(by_key) != len(rows) or len(rows) != 4 * 20 * 3:
        raise ValueError("Expected 20 paired seeds and three policies across four scenarios")

    scenarios = ("strong", "weak", "strong_to_weak", "weak_to_strong")
    seeds = range(400, 420)
    report = {}
    for scenario, original in zip(scenarios, figures["scenarios"], strict=True):
        baselines = {}
        for baseline in ("additive", "count"):
            gains = [
                100 * (int(by_key[scenario, seed, "union"]["completed"])
                       / int(by_key[scenario, seed, baseline]["completed"]) - 1)
                for seed in seeds
            ]
            estimate = float(np.mean(gains))
            bounds = interval(gains, seed=1327)
            np.testing.assert_allclose([estimate, *bounds],
                                       [original[baseline]["mean"], *original[baseline]["interval"]],
                                       rtol=0, atol=1e-12)
            baselines[baseline] = {"mean_percent": estimate, "interval_95_percent": bounds}
        report[scenario] = baselines
    wait_reduction = [
        100 * (1 - float(by_key["strong", seed, "union"]["first_wait_p95_s"])
               / float(by_key["strong", seed, "additive"]["first_wait_p95_s"]))
        for seed in seeds
    ]
    return {"completions": report, "strong_overlap_p95_dispatch_reduction_percent": {
        "mean_percent": float(np.mean(wait_reduction)),
        "interval_95_percent": interval(wait_reduction, seed=1327),
    }}


def audit_recovery(figure):
    rows = read_csv("recovery.csv")
    pairs = {(int(row["seed"]), int(row["burst"])): row for row in rows}
    seeds = range(500, 520)
    bursts = (50, 55, 60, 65, 70)
    if len(pairs) != len(rows) or len(rows) != len(seeds) * len(bursts):
        raise ValueError("Expected one recovery pair for each seed and burst size")
    statuses = {"recovered", "not_recovered"}
    if any(row[arm] not in statuses for row in rows for arm in ("spread", "clustered")):
        raise ValueError("This replication requires all recovery pairs to be eligible")
    differences = []
    for seed in seeds:
        differences.append(np.mean([
            int(pairs[seed, burst]["spread"] == "not_recovered")
            - int(pairs[seed, burst]["clustered"] == "not_recovered")
            for burst in bursts
        ]))
    for burst, original in zip(bursts, figure["by_burst"], strict=True):
        counts = {arm: sum(pairs[seed, burst][arm] == "not_recovered" for seed in seeds)
                  for arm in ("spread", "clustered")}
        if {"burst": burst, "pairs": len(seeds), **counts} != original:
            raise ValueError(f"Recovery figure values differ at burst size {burst}")
    estimate = float(np.mean(differences))
    bounds = interval(differences, seed=151)
    np.testing.assert_allclose([estimate, *bounds],
                               [figure["aggregate"]["difference"], *figure["aggregate"]["seed_bootstrap_interval"]],
                               rtol=0, atol=1e-12)
    return {"pairs": len(rows), "reduction_percentage_points": 100 * estimate,
            "interval_95_percentage_points": [100 * value for value in bounds]}


def check_trace_summary(figure):
    summaries = json.loads((ROOT / "evidence" / "trace.json").read_text())
    report = {}
    for key, original in zip(("primary", "within_project", "within_user"), figure["references"], strict=True):
        result = summaries[key]["effects"]["pooled"]
        if any(result[field] != value for field, value in original.items() if field != "label"):
            raise ValueError(f"Trace figure values differ for {key}")
        report[key] = {"observed_percent": 100 * result["observed"],
                       "shuffle_mean_percent": 100 * result["permutation_mean"],
                       "pairs": result["pairs"]}
    return report


def main():
    figures = json.loads((ROOT / "figures" / "summary.json").read_text())
    print(json.dumps({
        "admission_recomputed": audit_admission(figures["admission"]),
        "recovery_recomputed": audit_recovery(figures["recovery"]),
        "trace_figure_checked_against_archived_summary": check_trace_summary(figures["trace"]),
    }, indent=2))


if __name__ == "__main__":
    main()
