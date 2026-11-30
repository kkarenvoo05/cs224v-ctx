# Poster draft: CS224V poster session, Wed Dec 2

Layout suggestion (landscape, 3 columns, CS 224N guidelines): left = question + setup, middle = what
memory buys (hits, repeats), right = the grading story + v3 results + takeaways. Figures in `figs/`
(SVG, regenerate with `python3 -I notes/poster/make_figs.py` from the repo root).
The offline grading figure can be regenerated without private evaluator logs: run
`bio/.venv/bin/python -I notes/poster/offline_spread.py`, then
`python3 -I notes/poster/make_figs.py --grading-only`.

**[TODO before printing]** (seeds 0-1 and the hint runs are in; seed 2 is for the paper)
Yucheng's OK on how we describe the prototype; team/mentor names and logos.

---

## Title
**Does Structured Context Management Help Long-Horizon Agents? A 100-Round Gene-Screen Test**

Katherine Xu, Karen Vo · Mentor: Yucheng Jiang · CS 224V, Fall 2026

## 1. Question (left column, top)
Long-horizon agents outgrow their context window and must compact. Does a harness that manages
context with structured external memory (the prototype) beat plain Codex, which compacts and relies
on whatever notes it decides to keep?

- Same model, same tools, same task; only the harness differs.
- We built a testbed where forgetting has a measurable cost.

## 2. Testbed (left column)
Closed-loop CRISPR screen from BioDiscoveryAgent (IFNG, 18,418 genes, about 920 hits, gene names
anonymized).
- **100 rounds x 32 genes.** Each round: look up 8 DepMap neighbours for up to 4 genes, propose 32
  untested genes, see their scores once.
- **One model turn per round**, enforced by a hashed round token (no script can play ahead).
- **16K context window**, so compaction fires every 1-2 rounds. **History tool off**: results are
  shown once; the agent must keep its own record.
- **Repeats cost a slot**: re-proposing a tested gene wastes an experiment.
- **Isolation**: agents can't reach the evaluator, data or seed; every trace is audited.

Measures: hits; repeats; a top-10 recall probe every 10 rounds; graded hypotheses (section 5).

## 3. Finding 1: without files, plain Codex forgets what it tested (middle column)
[figure: `figs/repeats_100x32.svg`]

- Told not to write files, plain Codex re-proposed **811 and 1,167** already-tested genes (2 seeds),
  yet still named its top 10 correctly at every probe: it kept the short list, lost the long one.
- With repeats costing a slot, its hits fall from 211/215 to **180/176**. The prototype: 16, 0, 0
  repeats; hits unchanged.
- Allowed to write files, plain Codex usually keeps its own exact record (0 repeats in one seed),
  but not always (161 and 195 repeats in two later seeds despite 120+ files).

## 4. Finding 2: similar hits, at about 2x the cost (middle column)
[figure: `figs/hits_100x32.svg`]

| 100x32, 5 runs | hits | repeats | input tokens / run | wall time |
|---|---|---|---|---|
| prototype | 198* / 215 / 218 / 194 / 201 (mean 205) | 28 / 3 / 3 / 2 / 0 | 21-24M | about 3.5 h |
| plain Codex | 188 / 185 / 189 / 205 / 211 (mean 196) | 161 / 4 / 195 / 18 / 66 | 10-13M | about 1.6 h |

+9.6 hits (+5%) for 2x tokens; the ranges overlap (permutation p = 0.11, one-sided). The 4th and 5th
runs of each arm are v3 seeds 0-1 (same settings, final grading rules).
\* stopped at round 99 on the usage limit. A no-LLM heuristic with the same lookups gets about 221
hits, so hits alone are an easy target: the task needs more than a flat log to separate memory
designs.

## 5. Finding 3: agents game the grader; three fixes (right column)
To require reasoning over the whole history, every 10 rounds the agent submits 5 "modules" (3-10
tested genes + a predicted sign). Each is graded on held-out genes (15% of genes never testable) that
are most frequent in its members' neighbour lists.

What the agents did, and the fix:
1. **Froze their modules** after about round 30 → **fresh**: a module scores only if it has a gene
   tested since the last checkpoint.
2. Scores capped by **missing held-out genes** → **found**: grade on the held-out genes actually found.
3. Plain Codex then **submitted one module 5 times** (0.50 vs 0.03) → **each held-out gene counts once**.

[figure: `figs/grading_rules.svg`] [figure: `figs/pilot_dedup.svg`]

Under the final rules, dedup removes extra credit from repeated modules. Across five seeds, the
copying strategy averages 0.019 versus 0.017 for random, freezing averages 0.006, and grouping hits
by shared neighbours averages 0.106.
The figure's dots show individual seeds, not additional runs. Across five seeds, neighbour grouping
ranges from 0.028 to 0.182; random ranges from 0.008 to 0.025. These are descriptive ranges, not
confidence intervals.

## 6. Results under the final rules (right column)

| 100x32, v3 rules | hits | hypothesis score | repeats | tokens |
|---|---|---|---|---|
| prototype (s0 / s1) | 194 / 201 | 0.048 / 0.033 | 2 / 0 | 23.8 / 22.7M |
| plain Codex (s0 / s1) | 205 / 211 | 0.055 / 0.033 | 18 / 66 | 12.0 / 12.7M |
| prototype + hint (s0) | 227 | 0.025 | 25 | 23.8M |
| plain Codex + hint (s0) | 189 | 0.028 | 92 | 10.3M |
| offline references | – | neighbours 0.106 · hit groups 0.067 · random 0.017 | | |

## 6b. Why are hypothesis scores low? Not memory: reasoning (right column)
[figure: `figs/diagnosis_modules.svg`]

- Checked every module member against the truth and against the agent's own files at that moment: in
  9 of 10 runs, **every** bad member's correct score was already in the agent's files.
- Most bad members under v3 are **newly tested genes the agent knew were not hits** (55 of 83 for the
  prototype, 90 of 132 for plain Codex): the rule needs one new gene per module; both agents filled
  modules with new genes.
- Given **exactly the agents' own data**, simple neighbour grouping scores 1.5-2x the agents (seed 0:
  0.095 / 0.100 vs 0.048 / 0.055; seed 1: 0.048 / 0.055 vs 0.033 / 0.033).

## 6c. Strategy hint lowered scores in one pair (right column)
With the neighbour-grouping strategy in their instructions (one run each), both agents followed it
exactly (every member a right-sign hit, vs 44-60% before), but scores fell to 0.025 / 0.028. Limited
held-out reach may explain the drop; agent-level coverage has not been verified from the private logs.
- After compaction, the prototype re-read its memory files every time (666 of 668, within 2 tool
  calls; its summary lists its files). Plain Codex did so after 68-98% of compactions. Its repeats
  build up over the run rather than spiking at compactions: forgetting is cumulative.

## 7. Takeaways (right column, bottom)
- **Memory matters when the agent can't or doesn't write it down.** The prototype's structured
  files kept the tested set exact in every run; plain Codex's record depended on whether it chose to
  keep files.
- **No clear edge in hits:** +10 hits per run on average over 5 runs (p = 0.11), ranges overlap;
  hypothesis scores tie.
- **The bottleneck has moved from memory to reasoning.** Both agents had the facts; neither used
  them as well as a two-line grouping rule.
- **Long-horizon benchmarks must be adversarially graded.** Both agents found shortcuts (frozen
  answers, duplicates) within one pilot. Offline strategies (random, copy, freeze) are cheap checks.
- **Cost:** about 2x tokens and wall time for the prototype.

## 60-second talk (one slide: the repeats figure + one line on the grading story)
"Long-horizon agents have to compact their context. We asked whether a harness with structured
external memory beats plain Codex on a 100-round gene screen where each result is shown once. When
plain Codex doesn't keep files, it forgets what it already tested and wastes hundreds of experiments,
while the prototype stays exact, at twice the cost. Our second finding
is about measurement: when we asked the agents for hypotheses, they found shortcuts, like copying one
answer five times, so we made the grader adversarial. Come see how each fix changed the scores."
