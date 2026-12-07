# Coverage-aware offline hypothesis strategy (Dec 6)

This is an offline experiment on the existing BioDiscoveryAgent testbed. It makes no model calls. The
question is whether selecting five modules to cover different candidate neighbours improves the final
(`fresh + found + dedup`) hypothesis score. The five-seed poster references were reproduced exactly
before interpreting the new scores.

## Setup and information boundary

Run `bio/.venv/bin/python -I bio/coverage_strategy.py` from the repo root. The script uses the same
100-round, 32-gene, 15%-reserved, DepMap-neighbour setup and the same `nbr` gene-selection policy as
`bio/hypothesis_baselines.py`. Each strategy sees identical tested genes at each of ten checkpoints
per seed. The script evaluates seeds 0–19; seeds 0–4 are the published reference seeds.

Module selection receives only revealed scores and hit flags for tested genes, the neighbour lists
already obtained by the ordinary lookup policy, and the newly tested set. It cannot access the
reserved-gene set, untested scores, or grader results. Scoring occurs only after selection through
the unchanged `grade_module` and `dedup_score` functions. Every selected module has 3–6 distinct
tested same-sign hits, at least one fresh member, and no member used in another selected module.
At every checkpoint, the script asserts that its revealed snapshot contains exactly the accepted
tested genes, every lookup passed to selection was made by the ordinary policy no later than that
checkpoint, and every fresh member is in the revealed snapshot. The selector accepts these three
visible objects as arguments and has no evaluator object or hidden-state input.

For each same-sign hit anchor, the new rule forms a candidate from up to four linked same-sign hits,
following the existing neighbour-grouping reference. If needed, it adds the best-linked fresh hit.
It then greedily selects up to five non-overlapping candidates. An untested neighbour contributes
one unit of predicted coverage, or two if at least two module members list it. A neighbour already
covered by a selected module contributes zero further units. Gene IDs break ties. This rule was fixed
before inspecting its scored results. The `cohesion_pool` control uses the same candidates and
non-overlap rule, but selects by the existing enrichment measure; this control was added after the
first coverage result and should be read as exploratory.

## Results

Mean of 20 seed-level scores (200 checkpoints per strategy):

| Strategy | Score | Eligible modules/checkpoint | Distinct held-out reached/checkpoint | Correct-sign share of reached | Modules below 3 held-out/checkpoint |
|---|---:|---:|---:|---:|---:|
| Random groups of known hits | 0.069 | 4.22 | 23.04 | 0.120 | 0.22 |
| Published neighbour-grouped reference | 0.115 | 3.92 | 17.50 | 0.263 | 0.70 |
| Same candidate pool, cohesion selection | 0.077 | 3.19 | 15.04 | 0.205 | 1.01 |
| Same candidate pool, coverage selection | 0.082 | 3.81 | 22.51 | 0.146 | 0.39 |

Coverage selection raised mean score by 0.0049 over same-pool cohesion selection (11 of 20 seeds
higher; seed-bootstrap 95% interval [−0.0035, 0.0138]). It reached 7.47 more distinct held-out genes
per checkpoint but had a lower correct-sign share. Against the published neighbour-grouped reference,
coverage selection scored 0.0331 lower (3 of 20 seeds higher; seed-bootstrap 95% interval
[−0.0460, −0.0201]). On the published five seeds alone, the new score was 0.0745 versus 0.1065 for
the neighbour-grouped reference. The baseline's five-seed scores matched the existing JSON exactly.

The extra reach did **not** compensate for lower precision. The modest gain over the same-pool
cohesion control is uncertain, and the new rule is clearly weaker than the published reference on
these 20 seeds. This is evidence against the simple claim that more distinct neighbour coverage by
itself fixes the low hypothesis scores. A better strategy would need to preserve high-quality
within-module grouping while diversifying *which* groups it chooses.

These are offline heuristic comparisons, not agent runs. The same `nbr` policy chooses tested genes
for all strategies, so the experiment isolates module construction and selection within that policy.
The 200 checkpoints are repeated observations within 20 seeds; the intervals resample seeds, not
individual checkpoints. The same-pool control is exploratory because it was introduced after seeing
the first result.

Artifacts: `bio/coverage_strategy.py`, `bio/runs/coverage_strategy_checkpoints.csv`, and
`bio/runs/coverage_strategy_results.json` (settings, seed scores, aggregate metrics, and bootstrap
intervals). The CSV records per-checkpoint score, eligibility, reach, correct-sign share, and
duplicate held-out memberships across modules. `notes/coverage_strategy_figure.pdf` is a paper-ready
figure; the PNG is for preview.
Rebuild both with `XDG_CACHE_HOME=/private/tmp MPLCONFIGDIR=/private/tmp MPLBACKEND=Agg python3 -I
bio/plot_coverage_strategy.py` if the system Python has matplotlib.
