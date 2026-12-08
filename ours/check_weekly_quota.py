"""Fail closed unless a recent Codex session shows enough weekly quota.

Usage: python3 -I ours/check_weekly_quota.py MAX_PERCENT MAX_AGE_HOURS
"""

import json
import sys
import time
from pathlib import Path

run_root = Path(__file__).resolve().parent / "runs"
limit = float(sys.argv[1])
max_age_hours = float(sys.argv[2])
sessions = list(run_root.glob("**/sessions/**/*.jsonl"))
if not sessions:
    raise SystemExit("No local Codex session log; run the small ledger smoke first")
latest = max(sessions, key=lambda p: p.stat().st_mtime)
age_hours = (time.time() - latest.stat().st_mtime) / 3600
if age_hours > max_age_hours:
    raise SystemExit(f"Newest quota record is {age_hours:.1f} hours old; run the small ledger smoke first")
for line in reversed(latest.read_text().splitlines()):
    try:
        weekly = json.loads(line).get("payload", {}).get("rate_limits", {}).get("secondary") or {}
        if weekly.get("window_minutes", 0) >= 10080:
            used = float(weekly["used_percent"])
            print(f"Weekly usage {used:.1f}% (from {latest.name})")
            if used > limit:
                raise SystemExit(f"Weekly usage exceeds the {limit:.1f}% launch cap")
            break
    except (ValueError, KeyError, TypeError):
        continue
else:
    raise SystemExit("Recent session has no weekly quota record; not launching full run")
