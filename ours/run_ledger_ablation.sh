#!/bin/bash
# Required-ledger plain-Codex intervention. Run `smoke` before `full`.
# The full run matches the paper's v3 plain-Codex settings except LEDGER=1.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
cd "$HERE/.."
MODE=${1:-smoke}
export FEATURES=depmap HISTORY=none GATE=1 LEDGER=1 NOFILES=0
if [ "$MODE" = smoke ]; then
  export REPORT_EVERY=0 HYPOTHESIS_EVERY=0 REPEAT_COST=1
  exec "$HERE/run_bda.sh" "${LEDGER_SMOKE_NAME:-ledger_smoke_3x4}" codex-shipped 16000 3 4 900
fi
if [ "$MODE" = full ]; then
  export REPORT_EVERY=10 HYPOTHESIS_EVERY=10 REPEAT_COST=1
  export HYP_FRESH=1 HYP_DENOM=found HYP_DEDUP=1 HYP_HINT=0
  export MAX_WEEKLY=${MAX_WEEKLY:-70}
  python3 -I "$HERE/check_weekly_quota.py" "$MAX_WEEKLY" 6
  exec "$HERE/run_list.sh" 16000 100 32 21600 ledger_base_r1:codex-shipped:LEDGER=1
fi
echo "Usage: ours/run_ledger_ablation.sh smoke|full" >&2
exit 2
