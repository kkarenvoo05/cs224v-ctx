"""Make a static paper figure from the coverage-strategy result JSON.

Run with a Python that has matplotlib installed::

    python3 -I bio/plot_coverage_strategy.py
"""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
data = json.loads((ROOT / "bio/runs/coverage_strategy_results.json").read_text())
seed_scores = data["per_seed_mean_score"]
summary = data["strategy_summary"]

strategies = ["hits", "nbr_hits", "cohesion_pool", "coverage"]
labels = ["Hit groups", "Neighbour groups", "Same-pool cohesion", "Same-pool coverage"]
colors = ["#89939b", "#246a85", "#b57b32", "#4a7e58"]
rng = np.random.default_rng(2037)

fig, (ax_score, ax_tradeoff) = plt.subplots(1, 2, figsize=(9.4, 3.5),
                                          gridspec_kw={"width_ratios": [1.2, 1]})
for i, (name, color) in enumerate(zip(strategies, colors)):
    values = np.array([seed_scores[str(seed)][name] for seed in range(20)])
    mean = values.mean()
    boot = values[rng.integers(0, len(values), (20000, len(values)))].mean(axis=1)
    lo, hi = np.quantile(boot, [0.025, 0.975])
    ax_score.scatter(np.full(len(values), i) + np.linspace(-0.14, 0.14, len(values)), values,
                     s=9, color=color, alpha=0.42, linewidth=0)
    ax_score.errorbar(i, mean, yerr=[[mean - lo], [hi - mean]], fmt="o", markersize=7,
                      capsize=4, color=color, ecolor=color, elinewidth=1.6, zorder=3)
    x = summary[name]["mean_distinct_heldout_reached"]
    y = summary[name]["correct_sign_share_of_reached"]
    ax_tradeoff.scatter(x, y, color=color, s=65, zorder=3)
    ax_tradeoff.annotate(labels[i], (x, y), xytext=(5, 4 if i != 0 else -13),
                         textcoords="offset points", fontsize=8)

ax_score.set_xticks(range(len(labels)), labels, rotation=24, ha="right")
ax_score.set_ylabel("Mean hypothesis score")
ax_score.set_title("a  Score across 20 seeds", loc="left", fontsize=10, weight="bold")
ax_score.set_ylim(bottom=0)
ax_tradeoff.set_xlabel("Distinct held-out genes reached per checkpoint")
ax_tradeoff.set_ylabel("Correct-sign share of reached genes")
ax_tradeoff.set_title("b  Reach versus precision", loc="left", fontsize=10, weight="bold")
ax_tradeoff.set_xlim(13, 26)
ax_tradeoff.set_ylim(0.08, 0.30)
for ax in (ax_score, ax_tradeoff):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#dddddd", linewidth=0.6)
    ax.set_axisbelow(True)
fig.tight_layout()
for suffix in ("pdf", "png"):
    fig.savefig(ROOT / f"notes/coverage_strategy_figure.{suffix}", dpi=220, bbox_inches="tight")
