"""A4: my own paired comparison of FIFO and SPT_PM on seeds 101-110.

For each seed both policies get the identical job stream, so the difference in
each row comes only from the policy (and its assumed breakdown rules).
The settings and results are saved to experiment_A4.json so they can be rechecked.
"""
import json
import statistics
from pathlib import Path

from backend.reference_engine import run_stochastic_policy_trial

SETTINGS = {
    "seeds": list(range(101, 111)),
    "horizon_min": 480.0,
    "arrival_interval_min": 5.5,
    "policies": ["FIFO", "SPT_PM"],
    "source": "backend.reference_engine.run_stochastic_policy_trial",
}
OUT_FILE = Path(__file__).with_name("experiment_A4.json")
METRICS = ["completed", "throughput_per_hour", "mean_waiting_min", "m2_downtime_min"]


def run_experiment():
    rows = []
    for seed in SETTINGS["seeds"]:
        row = {"seed": seed}
        for policy in SETTINGS["policies"]:
            result = run_stochastic_policy_trial(
                policy, seed,
                horizon_min=SETTINGS["horizon_min"],
                arrival_interval_min=SETTINGS["arrival_interval_min"],
            )
            row[policy] = {"orders": result["orders"], **{m: result[m] for m in METRICS}}
        assert row["FIFO"]["orders"] == row["SPT_PM"]["orders"], "paired seeds must give the same orders"
        rows.append(row)
    return rows


def describe(values):
    return {
        "mean": round(statistics.mean(values), 2),
        "sd": round(statistics.stdev(values), 2),
        "min": round(min(values), 2),
        "max": round(max(values), 2),
    }


def summarize(rows):
    summary = {}
    for policy in SETTINGS["policies"]:
        summary[policy] = {m: describe([r[policy][m] for r in rows]) for m in METRICS}
    summary["difference_SPT_PM_minus_FIFO"] = {
        m: describe([r["SPT_PM"][m] - r["FIFO"][m] for r in rows]) for m in METRICS
    }
    return summary


def main():
    rows = run_experiment()
    summary = summarize(rows)

    print("seed orders | completed FIFO SPT_PM diff")
    for r in rows:
        f, s = r["FIFO"], r["SPT_PM"]
        print(f"{r['seed']:>4} {f['orders']:>6} | {f['completed']:>13} {s['completed']:>6} {s['completed'] - f['completed']:>+4}")

    print()
    for name, block in summary.items():
        print(name)
        for metric, d in block.items():
            print(f"  {metric:<20} mean {d['mean']:>7} sd {d['sd']:>6} min {d['min']:>7} max {d['max']:>7}")

    if OUT_FILE.exists():
        stored = json.loads(OUT_FILE.read_text(encoding="utf-8"))
        print()
        print("Same results as the stored file:", stored["rows"] == rows and stored["settings"] == SETTINGS)

    OUT_FILE.write_text(
        json.dumps({"settings": SETTINGS, "rows": rows, "summary": summary}, indent=2),
        encoding="utf-8",
    )
    print()
    print("Saved:", OUT_FILE.name)


if __name__ == "__main__":
    main()