"""Recompute per-seed offline hypothesis references for the poster (no model calls).

Run from the repository root with ``bio/.venv/bin/python -I notes/poster/offline_spread.py``.
The JSON output records the exact settings and individual seeds behind each bar.
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "bio"))
from hypothesis_baselines import run  # noqa: E402


def main():
    rules = {
        "v1": {"fresh": False, "denom": "fixed", "dedup": False},
        "v2": {"fresh": True, "denom": "found", "dedup": False},
        "v3": {"fresh": True, "denom": "found", "dedup": True},
    }
    out = {"rounds": 100, "batch": 32, "every": 10, "heldout": 8,
           "reserve": 0.15, "seeds": [0, 1, 2, 3, 4], "rules": {}}
    for label, options in rules.items():
        rows = [run(seed, 100, 32, 10, 8, 0.15,
                    options["fresh"], options["denom"], options["dedup"])
                for seed in out["seeds"]]
        out["rules"][label] = {
            "settings": options,
            "scores": {name: [row[0][name] for row in rows] for name in rows[0][0]},
            "hits": [row[1] for row in rows],
        }
    path = ROOT / "notes/poster/grading_rules_seeds.json"
    path.write_text(json.dumps(out, indent=2) + "\n")
    print(path)
    for label, rule in out["rules"].items():
        print(label, {k: round(sum(v) / len(v), 3) for k, v in rule["scores"].items()})


if __name__ == "__main__":
    main()
