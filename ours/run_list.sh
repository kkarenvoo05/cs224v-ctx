#!/bin/bash
# Run arms in order with the weekly-quota guard: run_list.sh CW ROUNDS BATCH WALL_S NAME:HARNESS[:ENV=VAL,...] ...
# Common env (FEATURES, HISTORY, REPORT_EVERY, GATE) passes through; per-arm ENV=VAL pairs are added for that arm.
set -u
CW=$1; R=$2; B=$3; WALL=$4; shift 4; MAX=${MAX_WEEKLY:-70}
HERE=$(cd "$(dirname "$0")" && pwd)
weekly() {
  python3 - "$HERE/runs" <<'PY'
import json
import sys
from pathlib import Path

files = list(Path(sys.argv[1]).glob("**/sessions/**/*.jsonl"))
if not files:
    print(0)
    raise SystemExit
latest = max(files, key=lambda p: p.stat().st_mtime)
for line in reversed(latest.read_text().splitlines()):
    try:
        limits = json.loads(line).get("payload", {}).get("rate_limits", {})
        weekly = limits.get("secondary") or {}
        if weekly.get("window_minutes", 0) >= 10080:
            print(weekly["used_percent"])
            break
    except (ValueError, KeyError, TypeError):
        pass
else:
    print("unknown")  # fail closed if a run has logs but no weekly limit record
PY
}
for spec in "$@"; do
  IFS=: read -r name harness extra <<< "$spec"
  u=$(weekly); echo "$(date) weekly quota ${u}%"
  python3 -c "import sys; sys.exit(0 if float('$u') <= $MAX else 1)" || { echo "STOP: weekly quota ${u}% > ${MAX}%"; exit 2; }
  if env ${extra:+$(echo "$extra" | tr , ' ')} "$HERE/run_bda.sh" "$name" "$harness" "$CW" "$R" "$B" "$WALL" > "$HERE/$name.log" 2>&1; then
    echo "$(date) $name exit 0"
  else
    rc=$?
    echo "$(date) $name exit $rc; stopping list"
    exit "$rc"
  fi
done
echo "$(date) list done; weekly $(weekly)%"
