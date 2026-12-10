# Does structured context management help long-horizon agents?

CS 224V final project by Katherine Xu and Karen Vo. We compare a research context-management prototype developed by Yucheng Jiang and collaborators with plain Codex on a 100-round simulated gene screen. The [paper](notes/paper/main.pdf) reports the agent results. [Experiment results](bio/RESULTS.md) and the [coverage analysis](notes/coverage_strategy_analysis.md) provide supporting detail.

## Run the local demo

The demo uses the real screen evaluator and a scripted agent under two memory conditions. It is free, needs no model account or research prototype, and illustrates how forgetting tested genes wastes proposals. The paper's main comparison uses language-model agents, so the demo is not a reproduction of those results.

From the repository root, with Python 3.10 or newer:

```sh
python3 -m venv bio/.venv
bio/.venv/bin/pip install -r bio/requirements.txt
bio/.venv/bin/python demo.py
```

The default run uses 40 rounds of 32 genes, the included screen data, and neighbours inferred from other screens. It prints cumulative hits and repeated proposals for a complete record and a three-round memory. To run 100 rounds with the paper's DepMap neighbour source, download the Achilles CSV from the [DepMap data release](https://figshare.com/ndownloader/files/49843176), save it as `data/depmap/achilles.csv`, then run:

```sh
bio/.venv/bin/python demo.py --rounds 100 --features depmap
```

The DepMap CSV is not redistributed here. The included BioDiscoveryAgent screen data retain their upstream [license](feasibility/data/biodiscoveryagent/LICENSE).

## What the code contains

| Path | Purpose |
| --- | --- |
| `demo.py` | Two-condition local demonstration |
| `bio/env.py`, `bio/evaluator.py` | Screen environment, hidden gene mapping, round API, and grading |
| `bio/baselines.py`, `bio/hypothesis_baselines.py`, `bio/coverage_strategy.py` | Scripted references and offline hypothesis study |
| `bio/llm_agent.py`, `bio/bda_mcp.py`, `ours/` | Agent and experiment runners used for the study; full runs need external model access and the research prototype |
| `audit/`, `bio/test_*.py` | Audits and tests |
| `bio/runs/` | Selected result summaries; raw model conversations and private evaluator records are not part of the submission |
| `notes/paper/` | Paper source, references, figures, and compiled PDF |

The exact task prompts used by the earlier paired pilots are `bio/pilot_100x32_prompt.md` and `bio/pilot_30x16_prompt.md`. The paper's final task text is in its appendix. The prototype is an external research release used with its author's permission; it is not included in this repository.

## Check the implementation

After installing requirements, run the evaluator, memory, and audit tests:

```sh
bio/.venv/bin/python -m pytest -q bio/test_env.py bio/test_checkpoint.py bio/test_compaction.py bio/test_evaluator.py audit/test_audit.py
```

The offline coverage study uses the DepMap CSV and writes `bio/runs/coverage_strategy_checkpoints.csv` and `bio/runs/coverage_strategy_results.json`:

```sh
bio/.venv/bin/python -I bio/coverage_strategy.py
```

The study checks its first five seeds against `notes/poster/grading_rules_seeds.json`. Additional experiment setup, commands, controls, and result limitations are documented in [bio/EVALUATOR.md](bio/EVALUATOR.md) and [bio/RESULTS.md](bio/RESULTS.md). Reproducing the paper's agent runs requires model access, the external prototype release, and the DepMap CSV. The raw agent traces were excluded from this submission because they contain material from the research release.
