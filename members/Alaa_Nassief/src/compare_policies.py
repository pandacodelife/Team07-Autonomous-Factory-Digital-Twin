"""A4: my own paired comparison of FIFO and SPT_PM on seeds 101-110.

For each seed both policies get the identical job stream, so the difference
in each row comes only from the policy (and its assumed breakdown rules).
"""
from backend.reference_engine import run_stochastic_policy_trial

SEEDS = range(101, 111)


def main():
    print("seed orders | done FIFO SPT_PM diff | wait FIFO SPT_PM | downtime FIFO SPT_PM")
    diffs = []
    for seed in SEEDS:
        fifo = run_stochastic_policy_trial("FIFO", seed)
        spt = run_stochastic_policy_trial("SPT_PM", seed)
        assert fifo["orders"] == spt["orders"], "paired seeds must give the same orders"
        diff = spt["completed"] - fifo["completed"]
        diffs.append(diff)
        print(f"{seed:>4} {fifo['orders']:>6} | {fifo['completed']:>9} {spt['completed']:>6} {diff:>+4} "
              f"| {fifo['mean_waiting_min']:>10.2f} {spt['mean_waiting_min']:>6.2f} "
              f"| {fifo['m2_downtime_min']:>13.0f} {spt['m2_downtime_min']:>6.0f}")
    better = sum(1 for d in diffs if d > 0)
    same = sum(1 for d in diffs if d == 0)
    worse = sum(1 for d in diffs if d < 0)
    print()
    print(f"SPT_PM completed more jobs in {better} seeds, the same in {same}, fewer in {worse}.")
    print(f"Mean difference in completed jobs: {sum(diffs) / len(diffs):+.1f}")


if __name__ == "__main__":
    main()
    