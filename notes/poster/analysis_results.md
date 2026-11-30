# Poster analyses (Nov 30)

## Offline grader spread

Recomputed the five seeded, no-LLM strategies with `offline_spread.py` at 100 rounds x 32 genes,
five modules every 10 rounds, 15% reserved genes, and the v1/v2/v3 grading settings in the JSON
output. The means reproduce the poster values. The revised grading figure shows each seed as a dot
over the five-seed mean. These are descriptive seed ranges, not confidence intervals.

| Seed | Random | Same-sign hits | Neighbour-grouped hits | Copy best module 5x | Frozen modules |
|---:|---:|---:|---:|---:|---:|
| 0 | 0.010 | 0.092 | 0.182 | 0.060 | 0.017 |
| 1 | 0.025 | 0.073 | 0.107 | 0.005 | 0.003 |
| 2 | 0.008 | 0.033 | 0.028 | 0.005 | 0.003 |
| 3 | 0.020 | 0.058 | 0.105 | 0.005 | 0.005 |
| 4 | 0.020 | 0.080 | 0.110 | 0.020 | 0.005 |
| Mean | 0.017 | 0.067 | 0.106 | 0.019 | 0.0065 |

The v3 neighbour-grouped reference ranges from 0.028 to 0.182; the two reported v3 agent seeds
are too few to establish a stable gap. Dedup prevents copies of one module from adding credit, but
one good copied module can still score above random on a particular seed (0.060 versus 0.010 on
seed 0). The poster wording now states the mean-level comparison and the rule's mechanism.

## Checkpoint coverage

`analyze_coverage.py` decomposes each final-rules checkpoint score into distinct held-out genes
reached by eligible modules and the fraction of those genes that are correct-sign hits. It also
counts modules that fail the minimum of three held-out genes, duplicate held-out memberships, and
module member precision. It verifies each reconstructed score against the evaluator's recorded
checkpoint score before exporting aggregate counts to `coverage_checkpoints.csv`.

The published repository omits `ours/evals/<run>/run.json` for the earlier v3 and hint runs. Their
aggregate diagnosis JSON does not contain modules or per-checkpoint held-out coverage, so the
hint-versus-no-hint coverage comparison requires those private evaluator files. Do not infer it
from the published aggregate scores alone. The new seed 2 evaluator records can be analyzed here
once each arm finishes.

As a public-data check of the scoring mechanism, `offline_coverage.py` decomposes all 50 checkpoints
per strategy (10 checkpoints x 5 seeds) under v3. The score is distinct correct-sign held-out genes
divided by 40, so reaching more held-out genes helps only when they are good predictions.

| Offline strategy | Mean eligible modules / checkpoint | Mean distinct held-out reached | Correct-sign hit share of reached | Mean score |
|---|---:|---:|---:|---:|
| Random | 2.88 | 16.18 | 0.041 | 0.0165 |
| Same-sign hits | 4.32 | 23.76 | 0.113 | 0.0670 |
| Neighbour-grouped hits | 3.74 | 16.62 | 0.256 | 0.1065 |
| Best module copied 5x | 2.80 | 2.66 | 0.286 | 0.0190 |
| Frozen modules | 0.22 | 1.10 | 0.236 | 0.0065 |

This shows a reach-versus-precision tradeoff in the offline strategies. Neighbour grouping reaches
fewer distinct held-out genes than random hit groups but predicts a much higher share correctly;
copying reaches very few after deduplication. It supports the proposed coverage analysis but does
not establish why the actual hint runs scored lower: their modules are needed for that comparison.

## Seed 2 attempt on Karen's account

The v3 seed 2 pair was started on Nov 30 with the documented settings. The baseline stopped making
evaluator progress after round 8 and repeatedly inspected tool definitions instead of proposing
round 9. Its 5-hour usage window reached about 60% (the weekly window about 10%). The run was
interrupted to avoid spending more quota on a stalled episode. The old `run_list.sh` continued to
the prototype arm after the interruption; it was stopped after round 1. These are **partial runs**
and must not enter the poster's five-run comparison or v3 table.

`ours/run_list.sh` now reads the actual weekly (`secondary`, 10080-minute) usage field and stops the
list when an arm exits unsuccessfully. The running Nov 30 process had already loaded the old script;
this fix applies to future launches. A complete seed 2 pair still needs a fresh run on an account
with enough model quota and a check that the agent progresses through a hypothesis checkpoint.
