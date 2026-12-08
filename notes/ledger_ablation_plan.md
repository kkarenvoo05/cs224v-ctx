# Required-ledger plain Codex experiment

## Question

The paper traces most high-repeat plain-Codex runs to saving results late and never backfilling early
rounds. Does a short bookkeeping requirement make the ordinary harness reliable from round 1, and at
what token/time cost? This tests a cheaper alternative to structured harness memory; it does not
change the model, tools, gene-selection objective, or hypothesis strategy.

## Conditions and interpretation

The intervention is `LEDGER=1` on `codex-shipped`. It requires `tested_ledger.jsonl` before the first
proposal, one record per returned test result after each round, and a read/filter against the file
before every proposal. The agent is still free to choose lookup genes, candidate genes, and modules.
The script rejects `LEDGER=1` with the prototype or `NOFILES=1`.

The full run uses the paper's final-grader settings: gpt-6.1-terra, 16K window, DepMap lookups,
100 rounds of 32, one turn per round, no history tool, top-ten report every ten rounds, hypothesis
every ten rounds with fresh/found/dedup rules, 15% held out, and repeat cost. The only intentional
task-text change relative to ordinary v3 plain Codex is the ledger instruction. The evaluator still
draws a private random gene permutation, so this first run is **not paired** with the published
plain-Codex runs. Treat it as a mechanism pilot, not an effect estimate.

## Run sequence

1. `bash -n ours/run_bda.sh ours/run_ledger_ablation.sh`; inspect the ledger sentence in the runner.
2. Run `ours/run_ledger_ablation.sh smoke` (three rounds, four genes, no hypotheses) to verify that
   the account and evaluator work and that the agent creates, updates, and reads the ledger. Audit
   the trace and final workspace. The smoke is not scientific data.
3. The full launcher fails closed unless a session log from the last six hours reports weekly usage
   at or below 70% (override with `MAX_WEEKLY` only after checking the actual quota). Then run
   `ours/run_ledger_ablation.sh full`. A past plain-Codex v3 run took about 100–113 minutes and
   roughly 12M input tokens; this condition can differ. Keep the laptop awake and plugged in.
4. Before using a result, require 100 completed rounds, evaluator/trace agreement, report and
   hypothesis checkpoints, and a manual review of every isolation flag. Keep partial runs out of
   comparisons.

## Measurements

- **Primary:** total repeated proposals and repeats per ten-round block; ledger completeness at the
  final round (accepted tested IDs represented in `tested_ledger.jsonl`).
- **Mechanism:** whether the ledger exists before round 1, whether each round's results are appended
  before the next proposal, whether the agent reads the file before proposals, and which earlier
  rounds are missing when any repeat occurs. A complete final file alone cannot establish that it
  was complete at earlier checkpoints; use the trace to check timing.
- **Secondary:** hits, accepted tests, top-ten report accuracy, hypothesis score, workspace files,
  input tokens, model requests, compactions, and wall time.
- Compare descriptively with the three published unhinted v3 plain-Codex runs (18, 66, and 213
  repeats). Their task seeds were independently drawn; do not call this a paired comparison or infer
  significance from one new run.

## Decision after the first full run

- If the ledger is complete from round 1 and repeats are near zero, report that explicit bookkeeping
  can prevent the observed failure in one run, then run a second independent ledger replicate if
  quota permits before making a reliability claim.
- If the ledger is complete but repeats persist, inspect whether the agent skipped the pre-proposal
  filter, parsed the file incorrectly, or re-proposed `already_tested` IDs.
- If the ledger is incomplete, report a prompt-adherence or persistence failure, not a failure of
  the ledger data structure itself.

No paper or contribution text changes until the run is audited and the result is reviewed.
