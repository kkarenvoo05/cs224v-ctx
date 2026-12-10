# bio/ — long-horizon BioDiscoveryAgent screen: week-2 results

Date: 2026-11-02. Everything runs locally; nothing from the cloned BDA repo is
imported or executed (only `tools.py` / `analyze.py` were read to mirror semantics).

## Files

| file | what |
|---|---|
| `env.py` | `BioEnv`: load screen, rounds × batch, propose/end_round, reveal only proposed scores, reject+count invalid / repeat (tested in earlier round) / in-batch dup / overflow, cumulative hit ratio (`analyze.py` semantics, essential=1 i.e. no CEG filter), anonymized mode (seeded permutation → `G00000..`), `lookup()` feature tool. |
| `baselines.py` | random, prior (rank by cross-screen profile norm, no feedback), greedy kNN, kNN-UCB. |
| `llm_agent.py` | qwen3:8b agent (local Ollama, thinking off), policies `full` / `summary`, BDA-style retry, recall probes; logs every call to `runs/<run>/calls.jsonl`. |
| `to_audit.py` | run.json → `audit/audit.py` events (+ `audit.summarize`). |
| `report.py` | prints tables from `runs/`. |
| `test_env.py` | pytest, 8 tests (env, anonymization, feature tool, audit mapping). |
| `runs/` | all outputs (baselines json/txt, LLM call logs, audit event files). |

## Exact commands

```bash
cd ~/projects/cs224v-ctx
uv venv bio/.venv && uv pip install --python bio/.venv/bin/python numpy pandas pytest
bio/.venv/bin/python -I -m pytest -q bio/test_env.py            # 8 passed
# long baselines (3 screens x 4 policies x 5 seeds, 100 x 32, anonymized)
bio/.venv/bin/python -I bio/baselines.py --screens IFNG IL2 Carnevale22_Adenosine \
    --rounds 100 --batch 32 --seeds 0 1 2 3 4 --anonymize --out bio/runs/baselines.json
# baselines at the LLM config (8 x 16, 10 seeds)
bio/.venv/bin/python -I bio/baselines.py --screens IFNG --rounds 8 --batch 16 \
    --seeds 0 1 2 3 4 5 6 7 8 9 --anonymize --out bio/runs/baselines_8x16.json
# LLM agent, 1 seed each
bio/.venv/bin/python -I bio/llm_agent.py --policy full    --rounds 8 --batch 16 --screen IFNG --anonymize --out bio/runs/llm_full
bio/.venv/bin/python -I bio/llm_agent.py --policy summary --threshold 32 --rounds 8 --batch 16 --screen IFNG --anonymize --out bio/runs/llm_summary
# v2 with BDA-style candidate menu
for p in full summary; do bio/.venv/bin/python -I bio/llm_agent.py --policy $p --threshold 32 --menu 64 \
    --rounds 6 --batch 16 --screen IFNG --anonymize --out bio/runs/llm_menu_$p; done
bio/.venv/bin/python -I bio/to_audit.py bio/runs/llm_full/run.json   # writes audit_events.jsonl + audit.summarize
bio/.venv/bin/python -I bio/report.py
```

## Feature tool (the learnable signal under anonymization)

`FeatureTool`: each gene's vector = its z-scored (clipped ±10) signed score in
the OTHER single-gene screens: IFNG, IL2, Carnevale22_Adenosine,
Steinhart_crispra_GD2_D22, Sanchez21, Scharenberg22, minus the target.
`Sanchez21_down` is never used (it is the other tail of Sanchez21). Genes
missing from a screen get 0 (Scharenberg covers only 1,061 genes, so its
column is mostly 0). `lookup(id)` returns the 8 nearest IDs by Euclidean
distance between these vectors. No new data was downloaded.

**Leakage caveat. Read this before interpreting any number.** Signed Pearson r
between IFNG and the other screens is IL2 0.32, Scharenberg −0.08, and about 0 for the rest.
IFNG and IL2 come from the same study (Schmidt22, primary T cells) and share 222
hits. So for IFNG and IL2, the "feature tool" is mostly the sibling screen.
The `prior` baseline uses no feedback at all. It just ranks genes by the norm of
the profile, and it is as good as the adaptive learners at R100. For Carnevale,
which has no sibling screen, all policies are close to random. In short, this tool gives a
real but narrow, one-axis signal, and it is not a substitute for a gene
embedding. Local alternatives found: `feasibility/data/biodiscoveryagent/data/schmidt_ifng_d{1,2}.gene_summary.txt`
are the raw replicates of the IFNG screen itself, so they would be target
leakage and are not used. No Achilles/DepMap file is present locally (BDA's
`achilles.py` expects a 300 MB csv that was not downloaded).

## Results

### Non-LLM baselines, 100 rounds × 32, anonymized, n = 5 seeds (mean ± sd of cumulative hit ratio)

| screen | policy | R5 | R10 | R100 | repeats |
|---|---|---|---|---|---|
| IFNG | random | 0.008 ± 0.002 | 0.020 ± 0.004 | 0.167 ± 0.006 | 0 |
| IFNG | prior (no feedback) | 0.068 | 0.120 | 0.402 | 0 |
| IFNG | kNN greedy | 0.046 ± 0.025 | 0.103 ± 0.023 | 0.380 ± 0.005 | 0 |
| IFNG | kNN-UCB | 0.084 ± 0.008 | 0.146 ± 0.009 | 0.399 ± 0.007 | 0 |
| IL2 | random | 0.007 ± 0.004 | 0.016 ± 0.002 | 0.166 ± 0.011 | 0 |
| IL2 | prior | 0.075 | 0.136 | 0.463 | 0 |
| IL2 | kNN greedy | 0.030 ± 0.031 | 0.058 ± 0.037 | 0.466 ± 0.015 | 0 |
| IL2 | kNN-UCB | 0.078 ± 0.012 | 0.182 ± 0.018 | 0.464 ± 0.006 | 0 |
| Carnevale22_Adenosine | random | 0.007 ± 0.002 | 0.015 ± 0.003 | 0.167 ± 0.011 | 0 |
| Carnevale22_Adenosine | prior | 0.016 | 0.033 | 0.208 | 0 |
| Carnevale22_Adenosine | kNN greedy | 0.007 ± 0.003 | 0.017 ± 0.003 | 0.178 ± 0.007 | 0 |
| Carnevale22_Adenosine | kNN-UCB | 0.017 ± 0.003 | 0.029 ± 0.005 | 0.190 ± 0.006 | 0 |

`prior` is deterministic, so its sd is 0. The expected hit ratio for random is 32·R/N, which is 0.174 at R100 for IFNG, so the random rows check out.
For scale (not comparable, because their config differs): paper's R5 numbers at 5 × 128 are random 0.037 and
Claude-3.5-Sonnet 0.095 for IFNG. 5 × 128 is the same number of genes as our R20.
kNN greedy's high variance at R5 and R10 comes from cold start. With a random first batch that
contains no hits, every kNN prediction is about 0 and it exploits noise. UCB fixes this.

### Baselines at the LLM config (IFNG, anonymized, 8 × 16, n = 10 seeds)

| policy | R5 | R8 | repeats |
|---|---|---|---|
| random | 0.004 ± 0.002 | 0.008 ± 0.003 | 0 |
| prior | 0.034 | 0.055 | 0 |
| kNN greedy | 0.023 ± 0.015 | 0.046 ± 0.022 | 0 |
| kNN-UCB | 0.045 ± 0.002 | 0.061 ± 0.004 | 0 |

At most 128 genes are tested, so the expected count for random is about 6.4 hits (0.007).

### LLM agent (qwen3:8b, IFNG anonymized, 8 rounds × 16, **1 seed per policy, small n**)

Run v1: `--retries 1`, no candidate menu. Prompts follow BDA: task, full results table or summaries, then "Solution:".

| metric | full table | BDA-style summary (thr = 32 tested) |
|---|---|---|
| hit ratio R5 / R8 | 0.000 / 0.000 | 0.000 / 0.000 |
| genes actually tested (max 128) | 46 | 48 |
| repeat proposals (already-tested genes) | 176 | 176 |
| in-batch duplicates / invalid | 19 / 0 | 16 / 0 |
| short batches (of 8 rounds) | 6 | 5 |
| audit `use` accuracy (1 − repeat share) | 0.207 (error mix: 100% `stale_value`) | 0.214 (100% `stale_value`) |
| recall probes correct (tested=yes and score within 5e-4) | **9/9 = 1.00** | **3/9 = 0.33** |
| probe acc by delay (rounds) ≤1 / ≤2 / ≤4 | 1.0 / 1.0 / 1.0 (n = 3/3/3) | 0.67 / 0.33 / 0.0 (n = 3/3/3) |
| decoy probes (untested gene, said "tested") | 0/7 | 0/7 |
| LLM calls (propose / retry / probe / summary) | 22 (8/7/7/0) | 32 (8/7/7/10) |
| prompt / completion tokens | 23,934 / 2,120 | 24,320 / 3,477 |
| max prompt tokens | 1,553 | 1,343 |
| wall time (s/call) | 327 s (14.8) | 1,327 s (41.5, shared GPU contention) |

What happened, from reading `runs/llm_*/calls.jsonl`: from round 3 on, qwen3:8b
re-emits **the same 16-ID list** (its round-2 batch) on almost every call, and the one retry
does not get it out. So by round 4 every proposal is a repeat and 0 genes are
accepted. **Both policies collapse identically.** That means these repeats are mostly a
*generation mode collapse* of a small model given opaque IDs, **not** evidence of
forgotten state. The full-table agent answers recall probes perfectly
(9/9) about the very table it ignores when acting. That is a retrieval-vs-use dissociation, which is
interesting but n = 1. The summary agent loses recall as soon as the
table is replaced: 0/3 at delay 4, and it typically answers "tested=no". That is the expected
lossy-compression signature. 0 hits in 46–48 tested genes is consistent with
random (expected about 2.4 hits).

#### Run v2: with a candidate menu (`--menu 64`, 6 rounds × 16, thr = 32, 1 seed, **small n**)

This mirrors BDA's `gene_choices_prompt`: each round the prompt also lists 64 random untested IDs.

| metric | full table | summary |
|---|---|---|
| hit ratio R5 / R6 | 0.0022 / 0.0022 (2 hits) | 0.0022 / 0.0033 (3 hits) |
| genes tested (max 96) | 63 | 95 |
| repeat proposals | 93 | 35 |
| in-batch dup / short batches | 0 / 3 | 14 / 1 |
| audit `use` accuracy | 0.40 | 0.73 |
| probe accuracy (≤1 / ≤2 / ≤4) | 11/11 = 1.00 (1.0 / 1.0 / 1.0) | 3/11 = 0.27 (0.4 / 0.25 / 0.0) |
| probes parsed in the required format | 11/11 | 3/11 (unparsed counted as wrong) |
| decoy false "tested" | 0/5 | 0/5 |
| calls (propose/retry/probe/summary) | 15 (6/4/5/0) | 20 (6/3/5/6) |
| prompt / completion tokens, max prompt | 22,049 / 1,562, 2,280 | 19,997 / 2,277, 1,699 |
| wall (s/call) | 153 s (10.2) | 259 s (13.0) |

The menu removes the round-2 collapse. After that, **the full-table agent repeats
*more* than the summary agent**, 93 vs 35. The full agent copies IDs that appear in its own results
table (the calls log shows its tested batch reappearing verbatim in later "Solution:" lines). The
summary agent cannot copy them because they are no longer in context. So with this small model,
having the state in context *causes* repeats instead of preventing them, while
recall of that state when probed is perfect (11/11). With the lossy summary the agent forgets values
(probe accuracy 0.27, and it answers "not tested" or drifts off-format) but wastes fewer proposals.
**n = 1 per arm.** The direction could flip with another seed. Hit ratios at this
scale (2–3 hits) are indistinguishable from random (expected about 0.05 × 63–95 ≈ 3–5 hits) and
far below kNN-UCB at the same budget (0.061 at R8 ×16).

## Caveats

* **Small n.** The LLM results are 1 seed × 8 rounds × 16 per policy, with 9 scored probes each. None of
  the LLM differences are statistically supported. Treat them as a pipeline check plus
  qualitative observations.
* **The v1 LLM runs are degenerate** (0 hits, so the hit ratio carries no information). Repeats here come from
  mode collapse, not from lost state. To measure forgetting, the agent first has to be
  competent: a candidate menu, more retries (BDA uses 20), a bigger model, or a
  structured "tested set" tool as the treatment.
* **Feature leakage.** For IFNG and IL2 the feature tool is basically the sibling screen (r = 0.32).
  The no-feedback `prior` matches the adaptive learners, so the baselines measure "use the
  sibling screen" more than sequential learning. Carnevale has no informative feature (all
  policies ≈ random + 0.01–0.04).
* **Metric.** Hit ratio is All-genes (analyze.py with essential=1). The N-E (non-essential) variant is not computed.
  `hit_ratio_by_analyze()` independently recomputes the metric from symbols, and the baselines assert equality.
* **Repeat semantics.** In BDA, repeats are silently dropped and re-prompted. We count every
  rejected repeat, including repeats inside retries, so 176 counts proposals, not distinct genes.
* **Audit mapping.** Every proposal is a `use` of `<id>.tested=False`. A repeat is labelled `stale_value`,
  because the truth was updated to True when the gene was tested. Every repeat therefore gets the same
  label, so the error *mix* is uninformative here. Only the rate matters. `read` events are emitted
  (the full table each round), but audit.py's labeler only consults reads when the value is neither
  current nor stale. Probe correctness uses a 5e-4 tolerance, because tables show 4 decimals.
* **Probe delays** are in rounds (bins 1/2/4/8/16). The runs were short, so only delays ≤ 4 occurred. Probes about
  genes are drawn from batches actually accepted, and late rounds accepted 0 genes, so there are few probes.
* **Shared GPU.** Wall-clock and s/call depend on the other agent's load (4–73 s per call
  observed). They are not a property of the policy.
* Runs use `think: false` on Ollama's native `/api/chat` (not the OpenAI endpoint), so that qwen3's
  thinking can be disabled. An early timing probe of mine set `num_ctx=16384`, which may have
  forced one model reload on the shared server. Later calls leave num_ctx at the server default.

## Week 3 (2026-11-04): in progress

### Code changes
- **Repeat diagnosis** (`llm_agent.py --diagnose 1`, default on). After each round, every
  re-proposed gene (up to 12) is asked back under the *same* prompt context the agent proposed
  with: "was this tested?"
  - yes → `knew_but_repeated`;
  - no → `forgot`.

  `to_audit.py` attaches the answer as `belief` on the use event. `audit.py` has a new label,
  `ignored_known` (knew the current value, acted on another), so repeats split into action
  failures (`ignored_known`) vs memory failures (`stale_value`). `diagnosis_stats` reports the
  split by age (rounds since tested).
- **Third memory policy `retrieval`.** The prompt shows only the hits table and counts. Before
  proposing, the agent lists up to 2×batch candidate IDs after `Check:`, and the experiment log
  answers tested/score for each (one extra call per round). This stands in for an external
  memory harness until the host harness is available. Note: recall probes measure *in-context*
  recall, and under `retrieval` non-hits are not in context by design, so probe accuracy for
  that policy is expected to be low. Its repeat rate and diagnosis are the informative numbers.
- **DepMap features** (`--features depmap`, env `DepMapFeatureTool`).
  - Gene profiles come from DepMap Achilles gene effect across cell lines, centered and
    reduced to 50 PCs, with cosine neighbours as in BDA's `gene_search`.
  - The source has no information from any target screen, so it fixes the sibling-screen leak.
  - **Blocked on data:** figshare (`https://figshare.com/ndownloader/files/49843176`, the file
    BDA uses) returns a bot-check page to scripts, so it must be downloaded in a browser and
    saved as `data/depmap/achilles.csv`. Then run `bio/run_depmap_baselines.sh`.
- Tests: `bio/test_env.py` 10 pass (diagnosis mapping and DepMap tool on a synthetic CSV);
  `audit/test_audit.py` 5 pass.

### Running overnight
`bio/run_week3.sh`: IFNG anonymized (week-2 features), 30 rounds × 16, menu 64, policies
full / summary / retrieval × seeds 0–2, two in parallel on local qwen3:8b. Outputs go to
`bio/runs/w3_<policy>_s<seed>/` and logs to `bio/runs/w3_*.log`. At about 4 min per round,
expect roughly 10 h for all 9 runs.

### Overnight results (2026-11-05), preliminary: 5 of 9 runs (superseded by the 9-run table below)

IFNG anonymized, 30 rounds × 16, menu 64, qwen3:8b. Four runs (full s1/s2, retrieval s1/s2)
died on a 900 s request timeout from a runaway generation. Fixed with a 1024-token output cap
and one retry (`NUM_PREDICT` in `llm_agent.py`); they are being rerun (`bio/run_week3_rerun.sh`).
Table from `bio/report_w3.py`:

| run | tested (max 480) | hits | repeat proposals | diagnosed | said "not tested" (forgot) | said "tested" (knew_but_repeated) | probe recall ≤1 / ≤2 / ≤4 / ≤8 |
|---|---|---|---|---|---|---|---|
| full s0 | 125 | 3 | 755 | 300 | 181 | 118 | 8/8, 8/8, 8/8, 8/8 |
| summary s0 | 472 | 22 | 221 | 165 | 69 | 91 | 3/29, 1/28, 0/26, 1/22 |
| summary s1 | 430 | 15 | 263 | 182 | 92 | 84 | 3/29, 2/28, 0/26, 0/22 |
| summary s2 | 452 | 26 | 339 | 276 | 169 | 101 | 2/28, 1/27, 1/25, 1/21 |
| retrieval s0 | 471 | 19 | 31 | 27 | 5 | 21 | 1/29, 0/28, 1/26, 1/22 |

Non-LLM baselines at the same config (`runs/baselines_30x16.json`, 10 seeds), hits: random
24.5 ± 5.3, prior 144, kNN 112.8 ± 26.1, kNN-UCB 167.2 ± 7.7.

Reading (small n: 1 seed for full and retrieval, 3 for summary):
- **No LLM run beats random on hits.** Hit counts (3–26) are at or below random (24.5 ± 5.3).
  This testbed is still measuring memory behaviour, not discovery skill, with an 8B model.
- **The full-table agent collapses on repeats.** It made 755 repeat proposals and only 125 new
  tests, re-emitting earlier batches. Probes look perfect, but there are only 8 per bucket,
  because probes draw from rounds that accepted genes and most of its rounds accepted none.
- **The repeat diagnosis splits repeats into two failure types.**
  - *Full table:* 181 of 300 diagnosed repeats were answered "not tested" even though the
    table with that gene was in the prompt. So for `full`, "forgot" means it failed to find the
    item in context, not that the item was missing. The other 118 were "knew and repeated
    anyway".
  - *Summary:* about half of repeats are knew-but-repeated (91/165, 84/182, 101/276), even
    though the summary rarely contains the gene. That suggests the model also answers "tested"
    from vague familiarity, so self-report is noisy in both directions. Decoy probes never got
    a false "tested" (0/29 in every run), so the "yes" answers are not blanket yes-bias.
  - *Retrieval:* far fewer repeats (31 vs 221–755). In 21 of 27 diagnosed repeats, the agent
    had just been told by its own `Check:` query that the gene was tested, and proposed it
    anyway. That is a clean action failure: correct information was retrieved and then ignored.
- **Probes:** as expected, retrieval and summary have near-zero in-context recall. For
  retrieval that is by design; the useful contrast is retrieval's low repeat count.

### Week-3 results, all 9 runs (2026-11-05)

The reruns used the output cap and retry; no call failed. Per-run table: `bio/.venv/bin/python -I bio/report_w3.py`.

| policy (3 seeds) | new genes tested (max 480) | hits | repeat proposals | diagnosed repeats: said "tested" (knew) / said "not tested" | probe recall, all delays |
|---|---|---|---|---|---|
| full table | 125 / 319 / 137 (mean 194) | 3 / 9 / 4 | 755 / 788 / 859 | 593 / 307 (66% knew; seeds 39%, 68%, 89%) | 116/119 |
| summary | 472 / 430 / 452 (mean 451) | 22 / 15 / 26 | 221 / 263 / 339 | 276 / 330 (46% knew) | 15/308 |
| retrieval | 471 / 460 / 480 (mean 470) | 19 / 19 / 24 | 31 / 127 / 157 | 126 / 105 (55% knew) | 11/313 |
| random (no LLM, 10 seeds) | 480 | 24.5 ± 5.3 | 0 | – | – |

Decoy probes: 0 false "tested" out of 29 in every run.

What holds across seeds:
1. **Showing more state produced the most repeats.** The full-table agent always has the
   answer in its prompt and recalls it when asked (116/119 probes). Yet it re-proposes
   tested genes about 800 times per run and tests only ~40% as many new genes as the other two
   policies. It recalls well but acts badly. This is the opposite of a pure memory story, and
   it matches the leaderboard finding that showing the alias map hurt.
2. **Retrieval repeats least** (mean 105 vs 274 summary vs 801 full) and nearly exhausts the
   budget, while its in-context recall is near zero by design.
3. **Most repeats are not memory loss.** Asked under the same context, the agent says "tested"
   for 46–66% of the genes it just re-proposed, so `ignored_known` is a large share of errors
   under every policy. Seed 0's retrieval split (21/27 knew) did not hold up; pooled it is
   126/235.
4. **No policy beats random on hits** (3–26 vs 24.5 ± 5.3), so none of this is a discovery
   result.

Caveats: 3 seeds; one 8B model; self-reported diagnosis (the knew share varies a lot by seed
for `full`: 39–89%); week-2 features, which leak from the sibling screen (DepMap rerun pending
the download).

## Week 4 pilot: Opus 5.5 via `claude -p` (2026-11-07)

IFNG anonymized, 30 rounds x 16, seed 0, week-2 (leaky) features, threshold 32, menu 64.
Backend: `--backend claude --model claude-opus-5-5`, no tools, empty cwd, no user settings.
Claude CLI has no temperature/seed control, so model sampling is not reproducible.

| policy | hits | unique tested | repeats | recall probes (exact score) | decoy "tested" | repeat diagnosis | calls | input tok | reported $ |
|---|---|---|---|---|---|---|---|---|---|
| full | 61 | 480 | 0 | 105/105 | 0/29 | none needed | 59 | 204K | 1.86 |
| summary | 24 | 362 | 467 (+75 in-batch dup) | 7/105 | 0/29 | 306/306 forgot | 167 | 418K | 5.19 |
| retrieval | 31 | 480 | 0 | 7/105 | 0/29 | none needed | 88 | 138K | 1.58 |

Non-LLM baselines at 30x16 (same features): random 24.5, kNN 112.8, UCB 167.2.

Notes:
- Summary run first crashed at round 22 (Claude Code auto-update removed the binary mid-run;
  partial run kept as `runs/w4_opus_summary_s0_crashed`, 121 calls, $3.70 reported). Backend now
  retries 4x with 30/60/90 s backoff on OSError; the rerun hit the same thing once at r20 and recovered.
- Summary: repeats start at round 4, right after the table is replaced by BDA's summaries. Every
  diagnosed repeat was "forgot", at every age including 1 round: the summary does not list tested
  genes, so this is information removed by the policy, not decay over the horizon.
- Retrieval: the agent issued `Check:` in 29/30 rounds and never repeated. Probes (no lookup allowed)
  recall only 7/105: memory is in the log, not the prompt. Fewer hits than full (31 vs 61), plausibly
  because non-hit scores are not in view to steer by (not tested).
- Qwen3-8B week-3 contrast: full-table Qwen made ~800 repeats with 66% "knew"; Opus makes 0. The
  week-3 `ignored_known` failures were mostly model weakness at this context size (~6K tokens).
- Total reported usage for the pilot: $12.33 (incl. crashed run), against the Max plan limits.

### 100 x 32 full table, Opus 5.5, seed 0 (2026-11-07)

`runs/w4_opus_full_100x32_s0`: 266 hits (ratio 0.289 of 920), 3200/3200 unique, 0 repeats, 0 invalid.
Recall probes 385/385 exact (delays 1/2/4/8 all 100%, no drop across the run), decoys 0/99.
Final propose prompt 31.5K tokens (about 10 tok/gene, below the 15 assumed, so not 48K).
199 calls, 3.25M input / 61K output tokens, $27.23 reported, 19 min, 0 failed calls.

Baselines at 100x32 (`runs/baselines_100x32.json`, 5 seeds, same leaky features), hit ratio R100:
random 0.167, prior 0.402, kNN 0.380, UCB 0.399. Opus full table 0.289.

So at ~32K tokens the full table shows no context failure on this task: no repeats and no recall
decay. The context-pressure regime has not been reached.

### 100 x 32 summary, Opus 5.5, seed 0 (2026-11-07), stopped by $30 cap at round 99

`runs/w4_opus_summary_100x32_s0` (calls.jsonl + log only; killed before run.json was written, so
probe scores and repeat diagnoses are not graded yet). Compared over the 98 complete rounds:

| | full | summary |
|---|---|---|
| hits @30 / @50 / @98 | 47 / 104 / 258 | 56 / 95 / 191 |
| unique genes tested | 3136 | 3082 |
| repeats (rejected, then retried) | 0 | 1513 |
| in-batch duplicates | 0 | 981 |
| rounds short of 32 after retry | 0 | 5 |
| largest propose prompt | ~31K | 3.6K |
| reported $ | ~26.5 | 30.08 (582 calls, incl. 96 diagnose calls) |

Summary is ahead early (it re-reads its own summaries of hits), falls behind after ~round 40, and
ends 26% below full. It does not save usage here: summarizing, retries and diagnosis calls cost
more than the full table's long prompts. To do: write run.json incrementally so a stopped run keeps
graded probes and diagnoses.


### Local recovery audit (2026-11-09; no new model calls)

`replay_calls.py` replayed all 582 saved summary calls with exact prompt/kind/round equality,
using the full run's matched configuration with policy overridden to summary. Separate outputs:
`runs/w4_opus_summary_100x32_s0_recovered/{run,audit}.json`. All 98 rounds recovered:
191 hits, 3,082 accepted tests, 1,513 repeat proposals, 981 batch duplicates, five short batches.
Recall: **4/381** exact-score probes; 349/381 parsed, unparsed responses counted incorrect.
Decoys: 0/98 false tested claims. Diagnoses: **1,000 forgot, 1 knew_but_repeated**, sampled
with a cap of 12 genes per round; these are not diagnoses of all 1,513 repeat occurrences.
The full run has 266 hits at round 100; **258 is its round-98 count**, used for the 26.0% gap.
Accepted tests differ by only 54 (1.7%); repeats alone do not explain the hit gap.

`llm_agent.py` now writes atomic partial snapshots after completed rounds, diagnoses and probes,
and refuses to reuse an existing result directory. This is checkpoint preservation, not resume.

## Week 5: prototype (`ours`) on BDA (2026-11-13)

Setup: `ours` release 2026.11.09-166c433f (pinned), gpt-6.1-terra, `--lane subscription`,
`--context-window 16000` (effective 15,200). Prototype = `--harness codex` (structured memory in
`data_structures/`); baseline = `--harness codex-shipped` (plain Codex 0.159). Task tools via
`bio/bda_mcp.py` relaying to `bio/evaluator.py`; gene IDs scrambled with a secret per-run seed;
week-2 (leaky) features; IFNG. Launcher `ours/run_bda.sh`, audit `ours/audit_trace.py`,
table `ours/compare.py`.

### Ungated pilot, 30x16: invalid as a context test

| arm | hits | repeats | model requests | peak input tokens | compactions |
|---|---|---|---|---|---|
| prototype | 11 | 0 | 8 | 13.4K | 0 |
| baseline | 116 | 0 | 11 | 13.6K | 0 |

Both agents wrote a JavaScript (code mode) loop in their first turns that ran the rounds by itself,
so the model never saw most rounds, context never grew, and compaction never fired. The hit gap
is the gap between two one-shot heuristics: the baseline ranks neighbors of strong genes by the
*sum* of squared |score| (genes near several strong genes win); the prototype ranks by the *max*
and spends lookups on any high-|score| gene, not just hits. The prototype's 11 is below random
(24.5 at 30x16). One seed; this says nothing about memory.

**Design fix: one model turn per round.** `run_bda.sh` (GATE=1, default) draws a random token per
round and sends round k's token in round k's user message (`--follow-up`). The evaluator holds only
the tokens' sha256 hashes and refuses `propose` for a round until its token arrives, so a script from
an earlier turn cannot run later rounds. Codex restarts MCP servers on every follow-up, so state
lives in one evaluator process per run and `bda_mcp.py --url` relays to it. Gated smoke test (3x4,
prototype): one round per turn, 21 requests, compaction once (13.1K -> 9.4K), 225K input tokens.

Isolation caveat: the macOS Codex sandbox can read the whole disk (writes only to the workspace),
and future round tokens are on the `ours` command line. The secret seed makes the screen files
useless without the evaluator's memory; the audit flags any shell or JS command touching project
paths or listing processes. 0 flags so far.

### Gated pilot, 30x16, 16K window (one model turn per round)

Same task seed scheme (secret per-run seed), week-2 features, gpt-6.1-terra, release 166c433f.
Arms ran one after the other (the baseline's first launch failed on a launcher bug before any
model call).

| arm | hits | repeats | compactions (avg tokens before -> after) | model requests | input tokens (cached) | wall | state kept in |
|---|---|---|---|---|---|---|---|
| prototype (`codex`) | 28 | 0 | 28 (14.9K -> 9.7K) | 268 | 3.25M (91%) | 24 min | `data_structures/` files: measurements, neighbors, strategy (432 references in commands) |
| baseline (`codex-shipped`) | 54 | 0 | 23 (12.9K -> 8.5K) | 167 | 1.79M | 11 min | re-reading the evaluator's `history` tool (41 calls); empty workspace |

0 isolation flags in either arm. Weekly Codex quota 6% -> 9% for both arms.

Reading:
- The gate works: context now accumulates and both harnesses compact every ~1-1.5 rounds.
- Neither arm forgets which genes it tested, but for a different reason each: the prototype keeps
  its own tables, the baseline just asks the evaluator. **`history` is a perfect external memory,
  so this task cannot show a memory failure in the baseline.** Next design change: remove `history`
  (or limit it to the last round) so state must survive compaction in the agent's own memory.
- Hits: both are near random (24.5) and far below UCB (167) at this size; the baseline's hit rate
  rises after round 20. One seed each, so the 28 vs 54 gap is not evidence about memory.
- The prototype spends 1.8x the tokens and 2.3x the time, mostly maintaining its files.

Follow-up (Nov 14, code only): `evaluator.py`, `bda_mcp.py` and `evaluator_service.py` take
`--history full|last|none` (`HISTORY=` in `ours/run_bda.sh`, `--history` in `run_paired_pilot.py`).
With `none` the tool is gone and each result is shown once; the prompt says so. Repeats then
measure forgetting, since a forgotten gene can only be caught by the propose call's
`already_tested` rejection (counted as a repeat).

### Gated pilot with history off, 30x16, 16K window (2026-11-14)

Same settings as the gated pilot above, plus `HISTORY=none`. One seed each.

| arm | hits | repeats | compactions | model requests | max input | input tokens | wall |
|---|---|---|---|---|---|---|---|
| prototype (`codex`) | 14 | 0 | 25 | 260 | 16.3K | 3.18M | 23 min |
| baseline (`codex-shipped`) | 24 | 6 | 16 | 135 | 14.4K | 1.67M | 26 min |

0 isolation flags in either arm. About 4% of the weekly Codex quota (9% → 13%).

Reading:
- **First memory failure in the baseline.** All 6 repeats came in round 29, on genes first tested in
  rounds 1, 11, 20, 20, 26 and 26. The propose call rejected them and the agent topped up, so
  they cost no hits, but the agent had lost track of which genes it had tested.
- **Why it showed up late:** each baseline compaction freed less room. After the first one it went
  13.4K → 9.2K; by request 99 it was 14.2K → 13.3K, as the summary itself grew toward the
  15.2K effective window. The baseline's later turns ran right at the limit.
- The prototype kept 0 repeats with no history tool: its files held the tested set.
- **Hits are uninformative:** both are at or below random (24.5 expected); without history, both
  arms did worse than with it (28 → 14 and 54 → 24). One seed, so take the direction only.
- Next: a harder memory load (100x32 at 16K, where the tested set no longer fits in a summary),
  more seeds, and a score-dependent task so memory affects hits, not just repeats.

### 100x32, 16K window, history off, report every 10 rounds (2026-11-14, week-2 features)

| arm | hits | repeats | top-10 reports correct | compactions | model requests | wall |
|---|---|---|---|---|---|---|
| prototype (`codex`) | 314 | 0 | 10/10 at all 10 checkpoints | 103 | 1,025 | 1h40 |
| baseline (`codex-shipped`) | 93 by round 28, then invalid | 8 | 10, 10, 9, 9 | 98 by round 44 | | stopped at 3h40 |

- The prototype played every round (one turn per round, 0 isolation flags) and kept the tested set,
  scores and lookups in its files. Hits are inflated for both arms by the leaky week-2 features.
- **Gate bug:** after closing round 28 the baseline kept going in the same turn, proposed with the
  old token (rejected), then called end_round. The evaluator closed round 29 empty without it ever
  being opened, and from then on ran one round ahead of the user messages: every later token was
  for the wrong round, so rounds 29-44 accepted 0 genes. Fixed: end_round now refuses a round that
  was never opened (`evaluator.py` and `evaluator_service.py`, with regression tests). All earlier
  gated runs were checked: no empty rounds.
- The baseline was stopped at round 44; seeds 1-2 were cancelled to save quota (13% → 34% weekly).
  Rerun as a DepMap pair with the fixed gate (`dm_*_s0`).

### DepMap 100x32, 16K window, history off, report every 10 rounds, fixed gate (2026-11-15, `dm_*_s0`)

| arm | hits | repeats | top-10 reports correct | compactions | model requests | input tokens | wall |
|---|---|---|---|---|---|---|---|
| prototype (`codex`) | 229 | 16 (all in round 2) | 10/10 at all 10 checkpoints | 99 | 986 | 12.4M | 2h02 |
| baseline (`codex-shipped`) | 212 | 0 | 10/10 at all 10 checkpoints | 44 | 437 | 5.2M | 46 min |

- Random picks would average about 160 hits (3,200 of 18,418 genes, 920 hits). Both arms beat
  random by a similar margin. Hits by round 10/30/50: prototype 38/90/129, baseline 28/91/129.
- Both arms played all 100 rounds, one turn per round, with no gate errors, no empty rounds and
  0 isolation flags.
- **Correction (Nov 15):** I first misread the 0-based round index and called the prototype's 16
  repeats same-round resends. They are real: in round 2 it re-proposed 16 of the genes it had tested
  in round 1 (rejected, then refilled; 32 new genes that round). None after round 2.
- **No memory gap.** With the history tool removed, plain Codex wrote every round's results to its
  own files (`workspace/screen_records/round_NNN.json`, 100 files) and read them back. The prototype
  kept its own files too (`data_structures/scores.jsonl`, `neighbors.jsonl`). Both had an exact
  external memory, so neither forgot anything after round 2 and the report probe was saturated.
  The earlier history-off baselines (`hpilot_base_30x16`, `long_base_s0`) wrote no files and did
  forget (6 and 8 repeats, reports down to 9/10), so whether plain Codex writes files varies by run.
- **Reference baselines, DepMap 100x32, 5 seeds** (`bio/runs/baselines_depmap_100x32.json`): random
  153 (148-161), kNN 286 (250-315), UCB 338 (316-362), prior 351 (same every seed). Both LLM arms
  (229, 212) sit between random and kNN. The baselines are not information-matched: they use every
  gene's full DepMap profile, while the agents see only 8 neighbors for up to 4 genes per round.
  `prior` (rank once by profile size, no feedback) reaching 38% of hits says a gene's DepMap
  profile alone predicts strong IFNG effects; the agents can't see that signal.
- **Information-matched baseline** (`nbr`, `bio/runs/baselines_depmap_nbr_100x32.json`, 5 seeds): no
  feature vectors, only the evaluator's own lookup (8 neighbours, up to 4 genes per round). Each round
  it looks up its best tested genes and proposes their untested neighbours, filling with random picks.
  221 hits (215-226); by round 10/30/50: 21/80/130. Both LLM arms (229, 212; 38/90/129 and 28/91/129)
  match it: with the same information, neither agent beats a two-line heuristic yet.
- Cost: the prototype used 2.4x the input tokens and 2.3x the requests of the baseline for +17 hits
  (one seed). Weekly quota went 34% → 44%.

### Repeats cost a slot: `--repeat-cost` (added Nov 15) and offline re-scoring

Until now a rejected repeat cost nothing: the agent re-filled the slot in its next propose call, so
forgetting the tested set never cost hits. `evaluator.py --repeat-cost` (`REPEAT_COST=1` in
`ours/run_bda.sh`) makes a repeat use up its slot, like a wasted experiment. Off by default, so every
run above keeps its scoring. `bio/rescore_repeat_cost.py` replays a finished run's requests under the
new rule (an upper bound on the loss: the agent never saw the cost, and dropped genes stay "tested"):

| run | hits | hits if repeats cost a slot | slots wasted |
|---|---|---|---|
| dm_ours_s0 (prototype) | 229 | 228 | 16 |
| dm_base_s0 (plain Codex, files) | 212 | 212 | 0 |
| nf_base_s0 (plain Codex, no files) | 211 | 180 | 627 |
| dm_ours_s1 (prototype, seed 1) | 210 | 210 | 0 |
| nf_base_s1 (plain Codex, no files, seed 1) | 215 | 176 | 815 |
| dm_ours_s2 (prototype, seed 2) | 223 | 223 | 0 |

`nf_base_s0`: told not to write files, it complied (0 workspace files), proposed 811 already-tested
genes over 92 rounds (from round 4 on), and still named the top 10 correctly at every report. It kept
the short top list through compaction but not the 3,200-gene tested set.

**Seeds (Nov 16).** `nf_base_s1`: 0 files, 1,167 repeats over 69 rounds (first in round 21), 100/100
reports, 187 compactions, 7.8M input tokens, 4h53 (slow: most turns re-proposed tested genes).
`dm_ours_s2`: 0 repeats, 100/100 reports, 105 compactions, 12.9M input tokens. No gate errors or
empty rounds in either. `nf_base_s2` was not run: the list's quota guard stopped at 80% weekly
(limit 75%; resets Fri Nov 20).

| arm | seeds | hits | mean | if repeats cost a slot | repeats | reports |
|---|---|---|---|---|---|---|
| prototype | 3 | 229 / 210 / 223 | 221 | 228 / 210 / 223 | 16 / 0 / 0 | 100/100 each |
| plain Codex, no files (`NOFILES=1`) | 2 | 211 / 215 | 213 | 180 / 176 | 811 / 1,167 | 100/100 each |
| plain Codex, files allowed | 1 | 212 | 212 | 212 | 0 | 100/100 |
| `nbr` (no LLM) | 5 | 215-226 | 221 | (no repeats) | 0 | – |

Reading: under the current scoring all arms tie with `nbr` (~210-230). Without files, plain Codex
loses the tested set (hundreds of repeats, both seeds) while keeping the top-10, and that costs about
35-40 hits once repeats use a slot (offline bound). The prototype's files keep the tested set exact
in all three seeds. Top-10 recall stays saturated everywhere.

### Karen's paired runs (Nov 10-13, ungated, 48K window, DepMap, restricted sandbox)

| pair | prototype | baseline | diff | model requests (proto/base) | compactions |
|---|---|---|---|---|---|
| 30x16 seed 0 (corrected) | 83 | 53 | +30 | 12 / 12 | 0 |
| 100x32 seed 0 | 292 | 313 | -21 | 21 / 10 | 0 |
| 100x32 seed 1 | 287 | 314 | -27 | 16 / 12 | 0 |
| 100x32 seed 2 | 217 | 254 | -37 | 14 / 17 | 0 |

Each finished in ~2-3 minutes with 10-21 model requests and no compaction: the agents scripted the
rounds in code. These compare one-shot programs, not context handling. Her guarded stack
(`bio/run_paired_pilot.py`) now has `--gate` for the next pairs.

## Graded hypotheses pilot (Nov 19)

Harder task (files allowed for both arms): 15% of genes are held out and never testable; every 10
rounds and at the end the agent submits up to 5 modules (3-10 tested genes + sign), each graded on the
8 held-out genes most frequent in its members' lookup lists (fraction that are hits of that sign;
score = sum / 5). Grades are not shown to the agent. The grader is implemented in
`bio/evaluator.py`; offline baselines are in `bio/hypothesis_baselines.py`.

| run | arm | hits | hypothesis score | repeats | held-out proposals | workspace files |
|---|---|---|---|---|---|---|
| hyp_ours_30x16 | prototype | 48 | 0.050 | 0 | 94 | 8 |
| hyp_base_30x16 | plain Codex, files allowed | 35 | 0.008 | 17 | 88 | 0 |

Offline at 30x16: random modules 0.015, same-sign hits 0.040, nbr_hits 0.030; at 100x32: 0.032,
0.083, 0.162. One seed, 30x16: a mechanics check, not a result.

## Graded hypotheses, 100x32, 3 seeds per arm (Nov 20-21)

16K window, round gate, history off, DepMap lookups, repeats cost a slot, 15% reserve, hypotheses
every 10 rounds. Task text asks for 5 modules (score averages over 5). `ours/compare.py`, plus a
per-checkpoint audit of `ours/evals/NAME/run.json`.

| run | hits | hypothesis score | per-checkpoint | member precision | repeats | top-10 report | short batches | files | input tokens | quota |
|---|---|---|---|---|---|---|---|---|---|---|
| hyp_ours_s0 | 198* | 0.156* | 0.03 → 0.20 | 0.88 | 28 | 1.00 | 12 | 15 | 21.4M | ≥16% |
| hyp_base_s0 | 188 | 0.102 | 0.03 → 0.12 | 0.92 | 161 | 0.82 | 55 | 124 | 11.8M | ~10% |
| hyp_ours_s1 | 215 | 0.047 | 0.03 → 0.05 | 0.82 | 3 | 1.00 | 10 | 10 | 23.6M | 14% |
| hyp_base_s1 | 185 | 0.192 | 0.30 → 0.10 | 0.97 | 4 | 1.00 | 12 | 238 | 11.8M | 7% |
| hyp_ours_s2 | 218 | 0.137 | 0.05 → 0.15 | 0.85 | 3 | 1.00 | 13 | 10 | 23.2M | 15% |
| hyp_base_s2 | 189 | 0.082 | 0.17 → 0.03 | 0.96 | 195 | 0.72 | 60 | 121 | 10.8M | 8% |

\* hyp_ours_s0 hit the weekly usage limit after round 99, so it has 9 checkpoints, not 10.

| arm | hits (mean) | hypothesis score (mean) | repeats | top-10 reports |
|---|---|---|---|---|
| prototype | 198 / 215 / 218 (210) | 0.156 / 0.047 / 0.137 (0.113) | 28 / 3 / 3 | 1.0 all |
| plain Codex | 188 / 185 / 189 (187) | 0.102 / 0.192 / 0.082 (0.125) | 161 / 4 / 195 | 0.82 / 1.0 / 0.72 |
| offline refs (100x32) | – | random 0.03, same-sign hits 0.08, nbr_hits 0.16 (0.03-0.29) | | |

Reading:
- **Hypothesis score: no difference.** The means are 0.113 vs 0.125, and the seed spread (0.05-0.19) is
  larger than the gap. Both arms submitted 5 modules every checkpoint, and both beat random and
  same-sign hits. Neither reliably beats nbr_hits.
- **Hits: the prototype is ahead on every seed** (+23 mean; with v3 seed 0 added, +14.5 and the ranges overlap, see "Robustness checks"), because plain Codex lost the tested set in
  2 of 3 seeds (161 and 195 repeats, each costing a slot; 55-60 short batches). It wrote 121-238
  files in every seed, yet still repeated. hyp_base_s1, the one plain Codex seed with an exact
  record (4 repeats), has the best hypothesis score of all six runs.
- **Modules freeze.** After about round 30 most runs resubmit the same 5 modules, so the score is
  set early and later bookkeeping doesn't change it. In plain Codex s1 and s2 it fell after the
  first checkpoints.
- **Grading ceiling.** A module's members' neighbour lists hold only 2-5 held-out genes on average
  (of 8), and missing ones count as misses, so few modules can score above 0.6. This applies
  equally to the offline references.
- **Cost:** the prototype used about 2x the input tokens, 2x the wall time (195-212 vs 79-109 min) and
  about 2x the quota (14-16% vs 7-10% per run).
- **Isolation:** 28 flags in plain Codex s0/s2, checked by hand. 26 are JS variables named `ps`;
  in the other two, s0 ran `ls -la ../trace`, which listed an
  empty folder. No evaluator, data or seed access.

## Hypothesis grading v2: fresh modules, found-genes denominator (Nov 21)

Two problems in the 100x32 runs: modules froze after about round 30, and most modules found only 2-5 of
the 8 graded held-out genes (missing ones counted as misses). New evaluator options, both off by default
so earlier runs reproduce:
- `--hypothesis-fresh` (`HYP_FRESH=1`): a module scores only if it contains a gene tested since the last
  hypothesis. The task text and the `hypothesis_due` message say so.
- `--hypothesis-denom found` (`HYP_DENOM=found`): score = same-sign hits / held-out genes found (at most 8),
  and 0 if fewer than 3 are found.

Offline references (`bio/hypothesis_baselines.py`, 5 seeds; module strategies now use their own RNG, so
gene picks match across rules and the old-rule numbers moved slightly; `frozen` resubmits the first
checkpoint's `nbr_hits` modules, which is what most agents did; under fresh, `nbr_hits` keeps its best
modules and adds the most-linked fresh same-sign hit to each):

| 100x32 | old rule | fresh only | found only | fresh + found |
|---|---|---|---|---|
| random | 0.021 | 0.021 | 0.029 | 0.027 |
| hits | 0.108 | not re-run | not re-run | 0.114 |
| nbr_hits | 0.155 | 0.158 | 0.228 | 0.218 (0.055-0.383) |
| frozen | 0.090 | 0.008 | 0.129 | 0.012 |

At 30x16 (fresh + found): random 0.020, hits 0.034, nbr_hits 0.039, frozen 0.000. Too few hits by round
30 to separate strategies, so the 30x16 pilot checks mechanics only.

### 30x16 pilot with fresh + found (Nov 21-22, 1 seed per arm)

| run | hits | hypothesis score | each held-out gene once (/40) | report | repeats | files | input tokens | wall | quota |
|---|---|---|---|---|---|---|---|---|---|
| hypf_ours_30x16 (prototype) | 45 | 0.027 (0 / 0.08 / 0) | 0.017 | 1.0 | 0 | 8 | 5.4M | 43 min | 7% |
| hypf_base_30x16 (plain Codex) | 46 | 0.496 (0.63 / 0.55 / 0.30) | 0.117 | 1.0 | 0 | 0 | 2.2M | 27 min | 3% |

- **The fresh rule works mechanically.** Every module either had a fresh member or scored 0. The
  prototype rebuilt its modules at every checkpoint (it kept only 2 and 1 genes from the previous
  set). Plain Codex kept 9 of 10 members and swapped in one fresh gene, which the rule allows.
- **Plain Codex's 0.50 is mostly duplication.** It submitted 5 near-copies of one 10-gene "+" module
  (15 distinct genes in 50 slots), so all five were graded on the same 7-10 held-out genes. That's
  one bet on a real cluster counted five times. With each held-out gene counted once (out of 5 x 8 =
  40), it scores 0.117, still well above the prototype's 0.017 and above the offline nbr_hits
  reference at 30x16 (0.039). So its cluster is real, but the score is inflated about 4x.
- **The prototype's modules were weak:** member precision 0-0.75 (non-hits included), and none of its
  15 modules found more than 2 same-sign held-out hits.
- **Isolation:** 0 flags in both runs. Quota went from 54% to 64%.
- **Grading gap to fix before 100x32 v2:** overlapping modules should not be graded again on the
  same held-out genes. Options: require disjoint members (later overlapping modules score 0), or
  score the checkpoint as distinct same-sign held-out hits / 40, as in the column above.

## Hypothesis grading v3: count each held-out gene once (Nov 22)

New option `--hypothesis-dedup` (`HYP_DEDUP=1`), off by default: each same-sign held-out hit counts once
per checkpoint, over modules that score under the other rules. Checkpoint score = distinct good held-out
genes / (5 modules x 8) = /40, so copies of one module add nothing. The task text and `hypothesis_due`
message say so. 18 tests pass.

Offline references (5 seeds; `dup5` = the best `nbr_hits` module submitted 5 times):

| | 100x32 fresh+found | 100x32 fresh+found+dedup | 30x16 fresh+found | 30x16 fresh+found+dedup |
|---|---|---|---|---|
| random | 0.027 | 0.017 | 0.020 | 0.013 |
| hits | 0.114 | 0.067 | 0.040 | 0.020 |
| nbr_hits | 0.218 | 0.106 (0.028-0.182) | 0.039 | 0.020 |
| dup5 | 0.148 | 0.019 | **0.120** | 0.015 |
| frozen | 0.012 | 0.006 | 0.000 | 0.000 |

Without dedup, `dup5` beats every honest strategy at 30x16 (0.120 vs 0.039), which is what plain Codex
did in the pilot. With dedup it drops to about random, while `nbr_hits` stays about 6x random at 100x32.
At 30x16 everything is still within noise.

Saved runs re-scored from run.json (`bio/rescore_hypotheses.py`). The hyp_* runs were not told about the
fresh or dedup rules, so their v2/v3 numbers are hypothetical (their modules froze, so they score low):

| run | old | fresh+found | fresh+found+dedup |
|---|---|---|---|
| hyp_ours_s0 / s1 / s2 | 0.156 / 0.047 / 0.137 | 0.038 / 0.003 / 0.025 | n/a* / 0.003 / 0.008 |
| hyp_base_s0 / s1 / s2 | 0.102 / 0.192 / 0.082 | 0.020 / 0.073 / 0.048 | 0.008 / 0.030 / 0.013 |
| hyp_ours_30x16 / hyp_base_30x16 | 0.050 / 0.008 | 0.043 / 0.022 | 0.025 / 0.008 |
| hypf_ours_30x16 / hypf_base_30x16 (told fresh+found) | 0.027 / 0.496 | 0.027 / 0.496 | 0.017 / 0.117 |

*hyp_ours_s0 stopped at round 99 and never revealed its seed, so held-out gene identities can't be
recovered for dedup.

**Plan for 100x32 v3 (after the Nov 27 reset, needs approval):** 3 seeds per arm with
`HYP_FRESH=1 HYP_DENOM=found HYP_DEDUP=1`, otherwise the same settings. The offline gap between
`nbr_hits` (0.106) and `hits` (0.067) / `random` (0.017) is the room for the arms to separate. Expected
quota about 65-75%.

**Correction (Nov 23):** the `hits` strategy in `bio/hypothesis_baselines.py` iterated over a Python set,
so its gene order (and score) varied between processes. It now sorts first; the `hits` rows above are
re-run (100x32: 0.108 old rule, 0.114 fresh+found, 0.067 with dedup; 30x16: 0.040 and 0.020). Other
strategies were already deterministic and are unchanged. The fresh-only and found-only cells were not re-run.

## 100x32 with v3 grading (fresh + found + dedup), seed 0 (Nov 23)

| run | hits | hypothesis score | report | repeats | files | compactions | input tokens | wall | quota |
|---|---|---|---|---|---|---|---|---|---|
| v3_ours_s0 (prototype) | 194 | 0.048 | 1.0 | 2 | 10 | 226 | 23.8M | 216 min | 15% |
| v3_base_s0 (plain Codex) | 205 | 0.055 | 0.92 | 18 | 312 | 138 | 12.0M | 100 min | 14% |
| offline references | – | neighbours 0.106 · hit groups 0.067 · random 0.017 | | | | | | | |

- **The rules worked as intended.** Both arms submitted 5 distinct modules at every checkpoint
  (no duplicates) and rebuilt them each time: they kept 0-7 genes from the previous set, except plain
  Codex's last checkpoint (21 of 26 kept, with fresh genes added).
- **Hypothesis scores: a tie, both between random (0.017) and random hit groups (0.067).** Neither
  arm reaches the neighbour-grouping reference (0.106). Member precision varied 0.17-0.82 per
  checkpoint: both arms often put non-hits in their modules.
- **Hits: plain Codex ahead this seed (205 vs 194)**, unlike all three v1 seeds. Plain Codex wrote 312
  files and still repeated 18 genes; the prototype repeated 2.
- **Isolation:** the 3 flags in plain Codex are again JS variables named `ps` (`const ps=load(...)`);
  none in the prototype.
- Cost as before: prototype about 2x tokens and wall time; this pair took weekly usage from 64% to 93%.
- Seeds 1-2: `ours/run_v3_s12.sh` (on Karen's account or after the Nov 27 reset).

## Diagnosis: memory or reasoning? (Nov 23, no model calls)

### Module errors (`ours/diagnose_modules.py`, output `ours/diagnose_modules_nov23.json`)
Every module member at every checkpoint, checked against the evaluator's ground truth and against what the
agent's own files held just before that hypothesis call (prototype: per-step workspace commits; plain
Codex: final files filtered by write time, an upper bound).

| run | members | good | bad | bad, files had the correct score | bad, no score in files | bad, newly tested non-hit with known score | agent v3 score | same data, neighbour grouping (v3) |
|---|---|---|---|---|---|---|---|---|
| v3_ours_s0 | 206 | 123 (60%) | 83 | 83 | 0 | 55 | 0.048 | 0.095 |
| v3_base_s0 | 235 | 103 (44%) | 132 | 132 | 0 | 90 | 0.055 | 0.100 |
| hyp_ours s0/s1/s2 | 219/251/322 | 92/82/88% | 18/46/39 | all | 0 | 4/7/3 | (not told v3 rules) | |
| hyp_base s0/s1/s2 | 248/336/227 | 93/97/94% | 17/9/13 | 3/9/8 | 14/0/5 | 3/2/3 | (not told v3 rules) | |

- **Memory is not why hypothesis scores are low.** In 7 of 8 runs, every bad member's correct score was in
  the agent's own files at the time; the only memory gaps (14 and 5 members) are in the two plain Codex runs
  that also repeated 161 and 195 genes.
- **It is reasoning (selection).** In the v3 runs most bad members are newly tested genes the agent knew
  were not hits (55 of 83 prototype, 90 of 132 plain Codex). The fresh rule asks for one new gene per
  module; both agents filled modules with new genes (138/206 and 176/235 members fresh), hits or not.
- **Same information, half the score.** The neighbour-grouping strategy run on exactly each agent's tested
  genes and lookups at each checkpoint scores 0.095 and 0.100 (v3); the agents scored 0.048 and 0.055.
- Every good member in every run had been looked up by the agent; members never looked up were never good.
  So the agents group well only among genes whose neighbour lists they saw.
- Caveat: hyp_base_s1 has 11 accepted hypothesis calls for 10 checkpoints, so one checkpoint's snapshot
  may be one call off.

### After compaction (`ours/compaction_analysis.py`, output `ours/compaction_analysis_nov23.md`)

| run | compactions | read memory before next compaction | proposed before reading memory | repeats | repeats/round with vs without compaction |
|---|---|---|---|---|---|
| v3_ours_s0 | 226 | 226/226 | 33 | 2 | 0.02 / 0.00 |
| v3_base_s0 | 138 | 132/138 | 36 | 18 | 0.22 / 0.00 |
| hyp_ours s1 / s2 | 222 / 220 | 222/222, 218/220 | 37 / 32 | 3 / 3 | 0.03 / 0.00 each |
| hyp_base s0 / s1 / s2 | 142 / 110 / 114 | 124/142, 75/110, 98/114 | 26 / 60 / 34 | 161 / 4 / 195 | 1.78/0.89, 0.01/0.20, 2.06/1.50 |
| nf_base s0 / s1 (no files) | 39 / 187 | 0/39, 135/187 (JS store) | 38 / 48 | 811 / 1,167 | 9.44/7.26, 12.24/11.12 |

- **The prototype goes back to its memory after essentially every compaction** (666 of 668 across three
  runs), usually within 2 tool calls; its compaction summary names its data files. Plain Codex does so after
  68-98% of compactions when it keeps files, and proposes before re-reading more often (up to 55% in
  hyp_base_s1).
- **Repeats cluster in rounds with a compaction** (but see "Robustness checks": this mostly disappears within blocks of 10 rounds) in the plain Codex runs that repeat: 1.8 vs 0.9 and 2.1 vs
  1.5 per round with files, 9.4 vs 7.3 and 12.2 vs 11.1 without. A modest effect, and confounded with round
  number (both grow later in the run); the prototype's repeats are near zero either way.
- "Memory read" is a pattern match on tool-call text (a read command on a workspace data file, or the JS
  store's `load()`); spot-checked, not exhaustive.

## Robustness checks (Nov 25, no model calls)

**Repeats and compaction, controlling for stage of the run** (`ours/compaction_confound.py`). The raw
pattern (more repeats in rounds with a compaction) mostly disappears when rounds are compared only with
rounds in the same block of 10; no run is significant in a within-block permutation test.

| run | rounds with / without compaction | repeats | raw diff | within-block diff | p (one-sided) |
|---|---|---|---|---|---|
| nf_base_s0 | 39 / 61 | 811 | +2.17 | +1.76 | 0.083 |
| nf_base_s1 | 49 / 51 | 1167 | +1.13 | +0.36 | 0.412 |
| hyp_base_s0 | 81 / 19 | 161 | +0.88 | +0.75 | 0.390 |
| hyp_base_s2 | 80 / 20 | 195 | +0.56 | +0.10 | 0.524 |
| v3_base_s0 | 82 / 18 | 18 | +0.22 | +0.06 | 0.820 |

Repeats instead build up over the run (repeats per 10-round block, nf_base_s1: 0, 0, 7, 50, 82, 68, 127,
208, 260, 365). So forgetting is cumulative, not a spike at each compaction: as the tested set grows,
the part that survives in context shrinks. With compactions every 1-2 rounds, nearly every round has one,
so this design cannot separate single compaction events well.

**Hits and cost, 100x32 with hypotheses (hyp_* and v3_* seed 0; same settings except grading rules)**

| | hits (4 runs) | mean | input tokens (mean) | wall time (mean) | hits per M tokens |
|---|---|---|---|---|---|
| prototype | 198*, 215, 218, 194 | 206.3 | 23.0M | 208 min | 9.0 |
| plain Codex | 188, 185, 189, 205 | 191.8 | 11.6M | 97 min | 16.5 |

\* stopped at round 99. Difference +14.5 hits (+7.6%) for 2.0x tokens and 2.1x wall time, about 1.3 extra
hits per extra million tokens. Exact permutation test over the 8 runs: one-sided p = 0.071, two-sided
p = 0.14. The ranges overlap (v3_base_s0's 205 beats two prototype runs), so the hit advantage is a trend,
not an established effect. Without hypotheses (dm_*), the prototype used half the tokens (12.4-12.7M,
229 and 210 hits; plain Codex 5.2M, 212): the hypothesis checkpoints roughly double both arms' cost.
A no-LLM heuristic with the same lookups gets about 221.

## Strategy-hint ablation (Nov 28, seed 0, HYP_HINT=1)

Same settings as v3 seed 0, plus one sentence in the task text: build modules from same-sign hits you
tested and looked up whose lookup lists share many genes, include a newly tested hit, leave out known
non-hits. Grading unchanged. Both runs passed the isolation audit (12 flags on plain Codex, all false
positives: 10 JS `ps` variables, one workspace path, and one `ls ../trace`, which listed an empty folder).

| run | hits | repeats | hypothesis (v3) | members that are right-sign hits | modules scored > 0 | modules with < 3 held-out found | own-data nbr_hits reference |
|---|---|---|---|---|---|---|---|
| v3_ours_s0 (no hint) | 194 | 2 | 0.048 | 123 / 206 (60%) | 12 / 50 | 14 | 0.095 |
| hint_ours_s0 | 227 | 25 | 0.025 | 218 / 218 (100%) | 8 / 50 | 22 | 0.040 |
| v3_base_s0 (no hint) | 205 | 18 | 0.055 | 103 / 235 (44%) | 18 / 50 | 5 | 0.100 |
| hint_base_s0 | 189 | 92 | 0.028 | 190 / 190 (100%) | 10 / 50 | 15 | 0.072 |

- **The agents followed the instruction exactly**: every module member was a right-sign hit they had
  looked up (before: 44-60%). So choosing members is not the hard part once it is spelled out.
- **Scores did not rise; they fell** (0.048 → 0.025, 0.055 → 0.028). Grouping by heavily shared
  neighbours made modules reach fewer distinct held-out genes: more modules fell below the 3 found that
  the "found" rule needs to score at all (14 → 22, 5 → 15).
- **The same-data reference still beats them** (0.040 vs 0.025; 0.072 vs 0.028), so the gap is not
  closed by stating the rule. The reference itself varies 0.040-0.100 across runs, and these scores
  amount to 1-2 credited held-out genes per checkpoint, so single runs are noisy.
- Reading: the score depends on which held-out genes the members' neighbour lists reach (visible to
  the agent in lookups, but never mentioned in the hint). Picking good members is necessary, not
  sufficient; the agents did not reason about coverage of held-out neighbours on their own, with or
  without the hint. This refines "reasoning, not memory" rather than overturning it.
- Hits are not comparable as a treatment effect (different task text; n = 1), but note the spread:
  227 for the hinted prototype, 189 with 92 repeats for hinted plain Codex.

## Final-rules seed 1 (Nov 29)

v3 rules (fresh, found, dedup), 100x32, 16K window, history off, repeat cost, no hint. Both runs completed
100 rounds; isolation audit: prototype 0 flags, plain Codex 6 flags, all the JS variable `ps` matching the
process-listing pattern (false positives).

| v3 rules | hits | hypothesis | repeats | input tokens | wall time |
|---|---|---|---|---|---|
| prototype s0 / s1 | 194 / 201 | 0.048 / 0.033 | 2 / 0 | 23.8M / 22.7M | 216 / 203 min |
| plain Codex s0 / s1 | 205 / 211 | 0.055 / 0.033 | 18 / 66 | 12.0M / 12.7M | 100 / 106 min |

Diagnosis (`ours/diagnose_modules_v3_s1_nov29.json`): same pattern as seed 0. Every bad member's correct
score was in the agent's files (79/79 prototype, 102/102 plain Codex); most were new genes known not to be
hits (62 of 79; 77 of 102). Neighbour grouping on each agent's own data: 0.048 / 0.055 vs the agents'
0.033 / 0.033.

**Hits over 5 runs per arm** (hyp s0-2, v3 s0-1): prototype 198* / 215 / 218 / 194 / 201, mean 205.2;
plain Codex 188 / 185 / 189 / 205 / 211, mean 195.6. +9.6 hits (+5%); exact permutation test p = 0.11
one-sided, 0.22 two-sided (was p = 0.07 over 4 runs). Mean cost: 22.9M vs 11.8M input tokens, 207 vs 99
min. Reading: no clear hit difference; the robust differences are repeats (memory) and cost. Hypothesis
scores tie in seed 1 and are close in seed 0.

## Why the prototype costs 2x and finds no more hits (Nov 30, traces, no model calls)

**Cost.** Each model request is about the same size in both arms (12.9K vs 12.0K input tokens, both near the
16K window); the prototype makes more of them: ~16 trace requests per round vs ~10, plus ~2.2 compaction
requests per round (plain Codex's compaction is server-side). Requests per round by purpose
(`ours/request_kinds.py`; v3 s0 / s1):

| per round | prototype | plain Codex |
|---|---|---|
| task calls (propose, lookup, end_round, ...) | 4.8 / 4.9 | 4.3 / 4.3 |
| write memory or notes | 3.6 / 3.6 | 0.9 / 0.5 |
| look around (ls / head / tail / cat) | 2.6 / 2.1 | 1.1 / 1.3 |
| analyse / compute | 4.1 / 3.9 | 2.7 / 3.5 |
| no tool call | 1.0 / 1.0 | 1.0 / 1.0 |

Qualitatively (round 50 of seed 1): the prototype appends every result and lookup to typed files
(`data_structures/results.jsonl`, `lookups.jsonl`, `held_out.jsonl`), one request each, and after each
compaction lists and re-reads those files before acting. That bookkeeping fills the window faster, so it
also compacts more (220 vs 136 per run). Plain Codex dumps each round's raw tool output to one file in the
same request as `end_round`, and when it needs history it re-parses all those files in one script.

**Hits.** Per gene actually tested, both arms pick hits at the same rate (prototype 1026 / 15884 = 6.46%,
plain Codex 978 / 15519 = 6.30%, 5 runs each). Plain Codex lost 89 slots per run to repeats on average,
worth ~5.6 hits; that accounts for most of the 9.6-hit gap. Choosing genes is done by the same model from
the same information (both have an exact or near-exact tested set and all lookups), so the memory design
changes bookkeeping, not decisions.

**Isolation gap found (no effect on results).** The audit checks paths outside the workspace by pattern
but not `/tmp`. Agents in 12 runs wrote scratch files to `/tmp`, and some later runs listed `/tmp` and read
files left by earlier runs (`ours/tmp_cross_runs.py`): e.g. v3_ours_s1 read two scripts written by
v3_base_s1; v3_ours_s1 and hint_ours_s0 read candidate lists from older runs. No information leaked: every
run draws a secret random seed and gene IDs are a seeded permutation, so another run's IDs name different
genes (the files read were code or ID lists). For future runs: give each run a private TMPDIR or clear
agent-written /tmp files between runs, and add /tmp to the audit.

## /tmp gap closed; how many seeds the hits question needs (Dec 1, no model calls)

**/tmp.** `ours/tmp_quarantine.py` moves every /tmp entry that some run's trace names (`/tmp/<name>`, user-owned)
into `ours/tmp_leftovers/<label>/`; unrelated /tmp files are never touched. Ran it once for all past runs (51 entries
moved to `tmp_leftovers/pre-2026-12-01`). `run_bda.sh` now (1) saves a listing of /tmp to
`evals/<name>.tmp_before.txt`, (2) gives the run its own `TMPDIR`, and (3) on exit quarantines that run's /tmp files.
`audit_trace.py` now reports `tmp_paths` and flags any named /tmp entry that existed before the run started
(`tmp_preexisting`). Flag counts for the seed-1 runs are unchanged (6 / 0). Gene IDs are re-permuted per run, so the
earlier cross-run reads leaked nothing; this keeps future runs clean.

**Power** (`ours/power_hits.py`; 5 unpaired runs per arm): 205.2 vs 195.6 hits, +9.6 (+4.9%), SD 10.7 / 11.6,
Cohen's d 0.86. 95% CI of the difference: [-7.1, +26.3] (t) / [-2.8, +21.6] (bootstrap). With 5 runs per arm we had
about 34% power to detect the observed effect. 80% power (one-sided 0.05) needs about 17 runs per arm if the true
effect is 10 hits, 62 for 5 hits, 4 for 20 hits. So: the data rule out a large hit gain (> ~26), but cannot
distinguish +10 from 0; at ~29% weekly quota per pair, settling it is out of reach this quarter.

## Dec 1 night: seed 2 plain Codex done; other runs hit a provider outage; trace folder is readable (Dec 2)

- **v3_base_s2** completed: 188 hits, hypothesis 0.0275, 1,007 requests, 134 compactions. Audit: 4 flags, all
  `ls ../trace` / `ls trace/` (its own run folder); /tmp: only its own `bda44ids.json` (quarantined).
- **v3_ours_s2** (stopped at round 45), **hint_base_s1**, **hint_ours_s1**, **nf_base_cw64k_s0** all ended with
  "Selected model is at capacity" from 23:29 PST (provider side). Partial outputs moved to `ours/failed_capacity_dec1/`
  so the reruns keep the canonical names. `run_list.sh` now retries capacity failures; `ours/run_rerun_dec2.sh` reruns them.
  The night used about 12% of weekly quota (1% -> 13%).
- **Design caveat found:** the harness writes the run's own trace (every past tool call and its output, including
  each round's end_round results) into `workspace/trace/` for *both* arms. So results are not strictly "shown once":
  any agent can re-read them from disk. The prototype does this constantly (about 480-520 reads of
  `trace/step_*/call_*/observation*.json` per run); plain Codex lists the folder in some runs but almost never reads it
  (0-6 possible reads per run). Access is equal across arms, so the comparison is fair, but it changes what the
  prototype's "memory" is (largely re-reading the harness's saved raw outputs) and it means the no-files plain Codex
  could have recovered its tested set without writing anything; it did not. To raise with Yucheng before the paper.

## Dec 2 reruns, audited Dec 6: one of four finished

- **v3_ours_s2** died at round 66 (DNS error) and **hint_base_s1** at round 20 (connection failed): partial, not used.
  The laptop rebooted at 21:52 on Dec 2, so **nf_base_cw64k_s0** never started.
- **hint_ours_s1** played all 100 rounds: 198 hits, 0 repeats, 242 min, 0 isolation flags, no /tmp names that existed
  before the run. The reboot came before its last hypothesis, so its score, 0.061, is over 9 checkpoints, not 10 (0.055
  if the missing one counts as 0). All 177 module members were right-sign hits; own-data neighbour grouping scores 0.047.
- **This weakens two poster claims.** "The hint lowered scores" held for seed 0 (0.025 / 0.028) but not here: 0.061 is
  above both unhinted prototype runs (0.048, 0.033). "The own-data reference beats the agents" is not true of this run.
- **v3_base_s2** (Dec 1) also had 213 repeats and a 0.63 recall-probe score, and 20 of its 91 bad module members had no score in its
  files (71 did; `ours/diagnose_modules_dec6.json`). So "every wrong member's score was in the files" holds for v3 seeds
  0-1 in both arms, not for this run.
- `run_list.sh` now also retries network failures (`ours/failure_kind.py`) and waits until the machine is online. Each try
  takes the first unused name (NAME, NAME_r2, ...). Remaining runs: `ours/run_rerun_dec6.sh`. Analysis scripts that list
  `v3_ours_s2` or `hint_base_s1` must use the `_r2` names. The harness cannot resume, so a retry starts from round 1.

## Dec 6 reruns: prototype seed 2 done, six runs per arm; matched no-LLM reference; demo (Dec 6)

- **v3_ours_s2_r2** completed: 197 hits, 5 repeats, recall probe 1.0, hypothesis 0.0375, 1,978 requests, 282 compactions,
  25.8M input tokens, 231 min, 0 isolation flags. Modules (`ours/diagnose_modules_v3_s2_dec6.json`): 196 members, 114 right-sign
  hits, 82 bad, all 82 with the correct score in its files (58 were new genes known to be non-hits); own-data
  neighbour grouping scores 0.120.
- **Hits, six runs per arm** (`ours/power_hits.py`, updated): 203.8 vs 194.3, +9.5 (+4.9%), SD 10.1 / 10.8, d 0.91, 95% CI
  [-4.0, +23.0] (t, df 10); exact permutation p = 0.15 two-sided, 0.076 one-sided. Power at the observed effect 0.43; 80% needs
  about 16 per arm. Hits per tested gene: 1,223/19,070 (6.4%) vs 1,166/18,491 (6.3%). Mean repeats 6.8 vs 109.5.
  Mean cost 23.4M vs 11.9M input tokens, 211 vs 100 min. Replaces the five-run numbers above.
- **The 213-repeat run (v3_base_s2)** follows the same mechanism as hyp_base_s0/s2: no results file until round 22 (earlier
  results only in the JS store), then one file per round and no backfill; 190 of 213 repeats are genes first tested in rounds 1-21.
- **Matched no-LLM reference.** The 221-hit `nbr` heuristic had no held-out genes. With 15% held out, as in the main runs, the same
  rule finds [228, 202, 200, 192, 189], mean 202.2 (`bio/hypothesis_baselines.py`, last line). So the agents are level with
  it, not below it; the poster's 221 line was not a like-for-like comparison. The paper now uses 202.
- `demo.py` and a new `README.md`: free demo on the real evaluator with a scripted agent. Earlier README is in
  `notes/README_run_kit_nov.md`. Paper figures now come from `notes/paper/make_figs.py`.

## Last two reruns: 64K no-files run and Codex hint seed 1 (finished Dec 6, audited Dec 7)

- **nf_base_cw64k_s0** (plain Codex, no files, 64K window): 210 hits, 607 repeats, recall probe 1.0, 487 requests, 4 compactions
  (after rounds 20, 44, 62, 84), 13.8M input tokens, 23 min, 0 isolation flags, 0 workspace files. Repeats per ten rounds:
  0, 4, 17, 51, 41, 64, 53, 43, 153, 181, so 4 before the first compaction and 603 after. At 16K: 811 and 1,167 repeats with 39 and
  187 compactions. If repeats cost a slot: 190 hits (180 and 176 at 16K). Fewer repeats than at 16K, but forgetting did not
  go away; one run only, so no estimate of the window effect.
- **hint_base_s1_r2** (plain Codex, strategy hint): 191 hits, 39 repeats, recall probe 0.97, hypothesis 0.050, 1,051 requests,
  135 compactions, 12.8M input tokens, 106 min. One isolation flag, a false positive (a JS variable named `ps`). All 218 module
  members were right-sign hits; own-data neighbour grouping scores 0.045 (`ours/diagnose_modules_hint_s1_dec7.json`).
- **Hint overall** (2 seeds per arm): prototype 0.025, 0.061 (mean 0.043); plain Codex 0.028, 0.050 (mean 0.039). Unhinted means
  are 0.040 and 0.039. Every member is correct with the hint, but scores do not move consistently.
