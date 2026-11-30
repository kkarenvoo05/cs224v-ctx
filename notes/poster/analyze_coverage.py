"""Checkpoint coverage of v3 agent modules, from private evaluator run.json files.

Run from the repository root, for example::

    python3 -I notes/poster/analyze_coverage.py v3_ours_s0 v3_base_s0 hint_ours_s0 hint_base_s0

Only aggregate counts leave the private evaluator directory. The output contains
no gene IDs, scores, evaluator seed, model trace, or prototype runtime files.
"""

import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "notes/poster/coverage_checkpoints.csv"


def analyze(name):
    path = ROOT / "ours/evals" / name / "run.json"
    run = json.loads(path.read_text())
    rows = []
    for checkpoint in run.get("hypotheses", []):
        mods = checkpoint["modules"]
        eligible = [m for m in mods if m.get("n_members", 0) >= 3
                    and m.get("fresh_members", 0) > 0 and len(m.get("heldout", [])) >= 3]
        reached = {g for m in eligible for g in m["heldout"]}
        credited = {g for m in eligible for g in m.get("good", [])}
        memberships = sum(len(m["heldout"]) for m in eligible)
        computed = len(credited) / 40
        if abs(computed - checkpoint["score"]) > 1e-8:
            raise ValueError(f"{name} round {checkpoint['after_round']}: score mismatch")
        rows.append({
            "run": name,
            "after_round": checkpoint["after_round"],
            "submitted_modules": len(mods),
            "eligible_modules": len(eligible),
            "modules_below_3_heldout": sum(m.get("n_members", 0) >= 3
                                            and m.get("fresh_members", 0) > 0
                                            and len(m.get("heldout", [])) < 3 for m in mods),
            "heldout_memberships": memberships,
            "distinct_heldout_reached": len(reached),
            "duplicate_heldout_memberships": memberships - len(reached),
            "distinct_correct_heldout": len(credited),
            "coverage_hit_rate": len(credited) / len(reached) if reached else 0,
            "checkpoint_score": checkpoint["score"],
            "mean_member_precision": (sum(m.get("member_precision", 0) for m in eligible) / len(eligible)
                                      if eligible else 0),
        })
    return rows


def main(names):
    if not names:
        raise SystemExit("Pass one or more evaluator run names")
    rows = [row for name in names for row in analyze(name)]
    if not rows:
        raise SystemExit("No completed hypothesis checkpoints in the selected runs")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(OUT)
    for name in names:
        subset = [r for r in rows if r["run"] == name]
        print(name, "checkpoints", len(subset),
              "eligible", sum(r["eligible_modules"] for r in subset),
              "of", sum(r["submitted_modules"] for r in subset),
              "mean distinct heldout", round(sum(r["distinct_heldout_reached"] for r in subset) / len(subset), 2),
              "mean coverage hit rate", round(sum(r["coverage_hit_rate"] for r in subset) / len(subset), 3),
              "mean score", round(sum(r["checkpoint_score"] for r in subset) / len(subset), 3))


if __name__ == "__main__":
    main(sys.argv[1:])
