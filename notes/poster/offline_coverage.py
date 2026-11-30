"""Decompose v3 offline strategy scores into held-out reach and precision.

Run from the repository root with ``bio/.venv/bin/python -I notes/poster/offline_coverage.py``.
This uses the same five seeds and evaluator rules as offline_spread.py; no model calls.
"""

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bio"))
from hypothesis_baselines import run  # noqa: E402


def main():
    rows = []
    for seed in range(5):
        _, _, checkpoints = run(seed, 100, 32, 10, 8, 0.15, True, "found", True, details=True)
        rows.extend(checkpoints)
    for row in rows:
        if abs(row["score"] * 40 - row["distinct_correct_heldout"]) > 1e-8:
            raise ValueError(f"Score decomposition failed: {row}")
    out = ROOT / "notes/poster/offline_coverage_checkpoints.csv"
    with out.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(out)
    for strategy in ("random", "hits", "nbr_hits", "dup5", "frozen"):
        subset = [r for r in rows if r["strategy"] == strategy]
        mean = lambda key: sum(r[key] for r in subset) / len(subset)
        reached = sum(r["distinct_heldout_reached"] for r in subset)
        correct = sum(r["distinct_correct_heldout"] for r in subset)
        print(strategy, "score", round(mean("score"), 4),
              "eligible modules", round(mean("eligible_modules"), 2),
              "distinct heldout", round(mean("distinct_heldout_reached"), 2),
              "correct/reached", round(correct / reached, 3) if reached else 0)


if __name__ == "__main__":
    main()
