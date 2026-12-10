# Paper outline (two-column draft; ACL style recommended by the course)

Working title: **Does Structured Context Management Help Long-Horizon Agents? A Controlled 100-Round Test**
Sources of the main comparison: `bio/RESULTS.md`. The offline coverage results are in
`notes/coverage_strategy_analysis.md` and `bio/runs/coverage_strategy_results.json`; the
required-ledger audit is in `ours/ledger_base_r1_monitor.txt`. Main figures come from
`notes/poster/make_figs_paper.py`; the coverage figure is `notes/coverage_strategy_figure.pdf`.
The Dec 4 reruns, 64K no-files run, hint seed 1, coverage study, and ledger pilot are reflected in `main.tex`.

## Abstract (~150 words)
Problem (agents compact context over long tasks) → setup (same model, prototype vs plain Codex, 100-round gene
screen, 16K window) → findings: (1) without files plain Codex wastes 811/1,167 experiments on repeats, prototype
at most 28; (2) with files allowed, hits do not differ detectably (+9.5 hits, CI [-4, +23]) at 2x cost;
(3) agents game naive hypothesis graders, fixed in three steps; (4) most incorrect hypothesis members were
already scored; (5) coverage-aware offline selection reached more held-out genes but scored below neighbour grouping.

## 1 Introduction
- Long-horizon agents and compaction; harness-level memory designs vs model-chosen notes.
- Why a controlled test: same model, tools, task; only the harness differs; forgetting has a measurable cost.
- Contributions (five bullets mirroring the findings, plus the testbed/grader as an artifact).

## 2 Related work
Agent memory / context management (MemGPT-style paging, summarisation, scratchpads); long-horizon agent benchmarks;
LLM agents for experiment design (BioDiscoveryAgent [Roohani et al., ICLR 2025]); reward hacking / grader gaming.

## 3 Testbed
3.1 Task: IFNG CRISPR screen, 18,418 anonymized genes, ~920 hits; DepMap neighbour lookups [Tsherniak 2017].
3.2 Controls: one model turn per round (hashed round tokens), results shown once (no history tool), repeat cost,
    16K window, per-run secret gene permutation, isolation audit (+ /tmp quarantine from Dec 1).
3.3 Arms: research context-management prototype developed by Yucheng Jiang and collaborators, provided by Jiang for this study (cite Jiang et al., unpublished manuscript), vs plain Codex; file-writing allowed except the ablation.
3.4 Measures: hits, repeats, top-10 report probe, hypothesis score (3.5).
3.5 Hypothesis grader and its three fixes (fresh, found, dedup); offline strategy checks (Fig 1 / Table).

## 4 Results
4.1 Forgetting without files (Fig 2). Cumulative, not tied to single compactions (`compaction_confound.py`).
4.2 Hits and cost (Fig 3, Fig 4; table of 6 runs/arm). Power: ~43%; about 16 runs/arm needed for +10 hits.
4.3 Why the cost: requests per round 18 vs 10 (memory writes, re-reads after compaction, own compaction calls).
4.4 Why no hit gain: same per-gene hit rate (6.5% vs 6.3%); lead = slots lost to repeats (~6 hits/run).
4.5 Why plain Codex sometimes repeats with files allowed (`notes/repeat_mechanism_nov.md`).
4.6 Hypothesis quality (Table 2): both ~half of neighbour grouping; hint effects are inconsistent.
4.7 Diagnosis (Fig 5): wrong members were known non-hits; same data + simple rule = 1.5-2x score.
4.8 Coverage-aware offline strategy (Fig 6): across 20 seeds, wider held-out reach came with lower
    correct-sign precision and a lower score than the published neighbour-grouped reference.
4.9 Required-ledger mechanism pilot: 100 rounds, exact final ledger and zero repeats, but recovered
    after the original six-hour limit. Keep it outside the main comparison and effect estimates.

## 5 Discussion
Memory vs reasoning; when structured memory pays (agent doesn't keep its own record); cost trade-off;
graders for long-horizon agents must be tested against shortcut strategies.

## 6 Limitations
Six runs/arm (underpowered for small hit effects); one task, one model, one main window size (one 64K
no-files run); prototype is a research release; instruction-only file ban in the ablation; hint
ablation is two runs per arm;
macOS sandbox is detection not prevention (audit + per-run permutation + /tmp quarantine).
Coverage is a fixed-policy offline selector test; checkpoints are clustered within seed. The ledger
continuation is an unpaired, outside-protocol pilot.

## Contributions
Karen's paragraph covers the shared repo and first prototype install, guarded macOS stack and paired
pilots, independent evaluator and runtime checks, `summary_set` and recall-delay controls, poster
seed-spread and checkpoint-coverage analyses, the 20-seed coverage study, and the required-ledger
intervention and audited continuation.

## Appendix
Task text and condition-specific prompt changes; concise scripted-strategy definitions. Code and result paths live in the README.
