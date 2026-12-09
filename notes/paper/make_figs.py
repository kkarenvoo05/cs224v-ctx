"""Paper figures (matplotlib), six runs per arm. The poster keeps its own five-run versions. Run from the repo root:
    <python with matplotlib> -I notes/paper/make_figs.py
Writes notes/paper/figs/fig*.pdf and .png (600 dpi). Inputs: ours/evals/<run>/run.json, the module
diagnosis JSONs, and the request breakdown from ours/request_kinds.py (numbers below, v3 seeds 0-2).
Offline strategy scores are from bio/hypothesis_baselines.py (5 seeds, Nov 23)."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

OUT = Path("notes/paper/figs")
PROTO, BASE = "#0072B2", "#D55E00"          # Okabe-Ito blue / vermillion
GREYS = ["#c8c8c8", "#8c8c8c", "#3c3c3c"]
plt.rcParams.update({
    "font.family": "Arial", "font.size": 9, "axes.labelsize": 9, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "legend.fontsize": 8, "axes.linewidth": 0.8, "xtick.major.width": 0.8, "ytick.major.width": 0.8,
    "xtick.direction": "out", "ytick.direction": "out", "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "pdf.fonttype": 42, "savefig.dpi": 600, "lines.linewidth": 1.2,
})


def rounds(name):
    return json.load(open(f"ours/evals/{name}/run.json"))["rounds"]


def panel(ax, letter):
    ax.text(-0.16, 1.04, letter, transform=ax.transAxes, fontsize=11, fontweight="bold", va="bottom")


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight")
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight")
    plt.close(fig)


PROTO_RUNS = [f"hyp_ours_s{k}" for k in range(3)] + ["v3_ours_s0", "v3_ours_s1", "v3_ours_s2_r2"]
BASE_RUNS = [f"hyp_base_s{k}" for k in range(3)] + [f"v3_base_s{k}" for k in range(3)]


def fig_repeats():
    """Cumulative repeated proposals: plain Codex without files vs with files vs the prototype."""
    fig, ax = plt.subplots(figsize=(3.5, 2.4))
    def cum(name):
        return np.concatenate([[0], np.cumsum([len(r.get("repeats", [])) for r in rounds(name)])])
    for name in BASE_RUNS:
        ax.plot(cum(name), color=BASE, lw=0.8, alpha=0.45)
    for name in PROTO_RUNS + ["dm_ours_s0", "dm_ours_s1", "dm_ours_s2"]:
        ax.plot(cum(name), color=PROTO, lw=0.8, alpha=0.6)
    for name, ls in (("nf_base_s0", "--"), ("nf_base_s1", "-")):
        c = cum(name); ax.plot(c, color=BASE, lw=1.6, ls=ls)
        ax.annotate(f"{int(c[-1]):,}", (len(c) - 1, c[-1]), xytext=(3, 0), textcoords="offset points", va="center", fontsize=8)
    ax.set_xlim(0, 100); ax.set_ylim(0, 1250)
    ax.set_xlabel("Round"); ax.set_ylabel("Cumulative repeated proposals")
    from matplotlib.lines import Line2D
    ax.legend([Line2D([], [], color=BASE, lw=1.6), Line2D([], [], color=BASE, lw=0.8, alpha=0.45),
               Line2D([], [], color=PROTO, lw=0.8)],
              ["Plain Codex, no files (2 seeds)", "Plain Codex, files allowed (6)", "Prototype (9)"], loc="upper left")
    save(fig, "fig1_repeats")


def fig_hits():
    """(a) cumulative hits, mean and range over 6 runs per arm; (b) final hits per run."""
    fig, (a, b) = plt.subplots(1, 2, figsize=(4.4, 2.3), gridspec_kw={"width_ratios": [2.2, 1]})
    finals = {}
    for runs_, color, lab in ((PROTO_RUNS, PROTO, "Prototype"), (BASE_RUNS, BASE, "Plain Codex")):
        curves = []
        for n in runs_:
            c = [0] + [r["cum_hits"] for r in rounds(n)]
            c += [c[-1]] * (101 - len(c))  # one run stopped at round 99
            curves.append(c)
        m = np.array(curves)
        a.fill_between(range(101), m.min(0), m.max(0), color=color, alpha=0.18, lw=0)
        a.plot(m.mean(0), color=color, lw=1.4, label=lab)
        finals[lab] = m[:, -1]
    a.set_xlim(0, 100); a.set_ylim(0, 230); a.set_xlabel("Round"); a.set_ylabel("Hits found")
    a.legend(loc="upper left"); panel(a, "a")
    rng = np.random.default_rng(0)
    for i, (lab, color) in enumerate((("Prototype", PROTO), ("Plain Codex", BASE))):
        v = finals[lab]
        b.scatter(i + rng.uniform(-0.12, 0.12, len(v)), v, s=14, color=color, zorder=3)
        b.hlines(v.mean(), i - 0.25, i + 0.25, color="black", lw=1.2)
    b.axhline(202, color="0.45", lw=0.8, ls=":")
    b.set_xticks([0, 1], ["Prototype", "Plain\nCodex"]); b.set_xlim(-0.5, 1.5); b.set_ylim(175, 230)
    b.set_ylabel("Hits after 100 rounds"); panel(b, "b")
    fig.tight_layout(w_pad=2.0)
    save(fig, "fig2_hits")


# requests per round by purpose, v3 seeds 0-2 (ours/request_kinds.py); compaction calls from audit.json
KINDS = ["Task tool calls", "Analysis", "Memory writes", "Re-reading files", "Compaction calls", "No tool call"]
REQ = {"Prototype": [[4.8, 4.1, 3.6, 2.6, 2.26, 1.0], [4.9, 3.9, 3.6, 2.1, 2.20, 1.0],
                     [4.9, 4.0, 3.7, 3.4, 2.82, 1.0]],
       "Plain Codex": [[4.3, 2.7, 0.9, 1.1, 0.0, 1.0], [4.3, 3.5, 0.5, 1.3, 0.0, 1.0],
                       [4.6, 2.4, 0.5, 1.6, 0.0, 1.0]]}


def fig_cost():
    fig, ax = plt.subplots(figsize=(3.5, 2.2))
    cols = ["#56B4E9", "#999999", "#E69F00", "#009E73", "#CC79A7", "#dddddd"]
    for i, arm in enumerate(["Prototype", "Plain Codex"]):
        v = np.mean(REQ[arm], axis=0); left = 0
        for k, x in enumerate(v):
            ax.barh(i, x, left=left, color=cols[k], height=0.55, edgecolor="white", lw=0.6,
                    label=KINDS[k] if i == 0 else None)
            left += x
        ax.text(left + 0.2, i, f"{left:.1f}", va="center", fontsize=8)
    ax.set_yticks([0, 1], ["Prototype", "Plain Codex"]); ax.invert_yaxis()
    ax.set_xlabel("Model requests per round"); ax.set_xlim(0, 20); ax.set_xticks(range(0, 21, 5))
    ax.legend(ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.32), fontsize=7.5)
    save(fig, "fig3_cost")


STRATS = ["Random\ngenes", "Random\nhit groups", "Neighbour\ngrouping", "Copied\nmodule", "Frozen\nmodules"]
GRADES = [("v1", [0.021, 0.108, 0.155, 0.098, 0.090]),
          ("v2 (fresh, found)", [0.027, 0.114, 0.218, 0.148, 0.012]),
          ("v3 (dedup, final)", [0.017, 0.067, 0.106, 0.019, 0.006])]


def fig_grading():
    fig, ax = plt.subplots(figsize=(3.6, 2.2))
    x = np.arange(len(STRATS)); w = 0.26
    for j, (lab, vals) in enumerate(GRADES):
        ax.bar(x + (j - 1) * w, vals, w, color=GREYS[j], edgecolor="black", lw=0.4, label=lab)
    ax.set_xticks(x, STRATS); ax.set_ylabel("Hypothesis score"); ax.set_ylim(0, 0.23)
    ax.legend(title="Grader version", title_fontsize=8, ncol=3, loc="lower center", bbox_to_anchor=(0.5, 1.0),
              handlelength=1.2, columnspacing=1.0)
    save(fig, "fig4_grading")


def fig_diagnosis():
    d = {r["run"]: r for f in ("ours/diagnose_modules_nov23.json", "ours/diagnose_modules_v3_s1_nov29.json",
                                        "ours/diagnose_modules_v3_s2_dec6.json", "ours/diagnose_modules_dec6.json")
         for r in json.load(open(f))}
    rows = [("Prototype, seed 0", "v3_ours_s0"), ("Prototype, seed 1", "v3_ours_s1"),
            ("Prototype, seed 2", "v3_ours_s2_r2"),
            ("Plain Codex, seed 0", "v3_base_s0"), ("Plain Codex, seed 1", "v3_base_s1"),
            ("Plain Codex, seed 2", "v3_base_s2")]
    parts = ["Hit with predicted sign", "New gene, known non-hit", "Other incorrect, score known", "Incorrect, no score in files"]
    cols = ["#0072B2", "#E69F00", "#999999", "#222222"]
    fig, ax = plt.subplots(figsize=(3.6, 2.5))
    for i, (lab, run) in enumerate(rows):
        r = d[run]; n = r["members"]
        vals = [r["good"], r["bad: fresh non-hit, score known"],
                r["bad: files had the correct score"] - r["bad: fresh non-hit, score known"],
                r["bad: no score in files"]]
        assert r["bad: files had a wrong score"] == 0 and sum(vals) == n, run
        left = 0
        for k, v in enumerate(vals):
            ax.barh(i, 100 * v / n, left=left, color=cols[k], height=0.6, edgecolor="white", lw=0.6,
                    label=parts[k] if i == 0 else None)
            left += 100 * v / n
    ax.set_yticks(range(len(rows)), [r[0] for r in rows]); ax.invert_yaxis()
    ax.set_xlim(0, 100); ax.set_xlabel("Module members (%)")
    ax.legend(ncol=2, loc="upper center", bbox_to_anchor=(0.4, -0.3), fontsize=7.5)
    save(fig, "fig5_diagnosis")


if __name__ == "__main__":
    fig_repeats(); fig_hits(); fig_cost(); fig_grading(); fig_diagnosis()
    print(sorted(p.name for p in OUT.glob("*.png")))
