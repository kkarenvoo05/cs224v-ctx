"""Information-matched, coverage-aware offline hypothesis reference.

Run from the repository root::

    bio/.venv/bin/python -I bio/coverage_strategy.py

Selection sees only revealed scores and hit labels, lookup lists obtained by the
ordinary ``nbr`` gene-selection policy, and which tested genes are fresh. The
reserved set and held-out scores are used only by the evaluator after selection.
The rule and tie breaks are fixed here before inspecting its scored results.
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bio"))
from baselines import _nbr_pick  # noqa: E402
from env import BioEnv  # noqa: E402
from evaluator import dedup_score, grade_module  # noqa: E402
from hypothesis_baselines import N_MOD, strategies  # noqa: E402

SEEDS = tuple(range(20))
N_GENES = 5
OUT = ROOT / "bio/runs/coverage_strategy_checkpoints.csv"
SUMMARY = ROOT / "bio/runs/coverage_strategy_results.json"


def select_modules(observed, looked, fresh, selection):
    """Choose up to five modules without an evaluator or hidden gene labels.

    ``observed`` maps only tested IDs to (revealed score, revealed hit flag).
    Candidate groups follow the existing neighbour-grouping baseline: same-sign
    hits with linked lookup lists, plus a fresh hit if needed.
    ``cohesion_pool`` ranks the same candidates by the existing baseline's
    enrichment measure. ``coverage`` is greedy on marginal predicted coverage:
    every untested neighbour contributes one unit, or two if at least two
    members list it. A neighbour covered by an earlier module contributes no
    further units. Member reuse is disallowed in both conditions.
    """
    if selection not in ("cohesion_pool", "coverage"):
        raise ValueError(selection)
    tested = set(observed)
    by_sign = {s: [g for g in sorted(observed)
                   if observed[g][1] and (observed[g][0] > 0) == (s == "+")]
               for s in "+-"}
    candidates = {}
    for sign, pool in by_sign.items():
        same = set(pool)
        enrich = {g: sum(h in same for h in looked.get(g, ())) for g in pool}
        for anchor in pool:
            anchor_neighbors = set(looked.get(anchor, ()))
            mates = [g for g in pool if g != anchor and
                     (g in anchor_neighbors or anchor_neighbors.intersection(looked.get(g, ())))]
            mates.sort(key=lambda g: (-enrich[g], g))
            members = [anchor] + mates[:N_GENES - 1]
            if len(members) < 3:
                continue
            if not any(g in fresh for g in members):
                available = [g for g in pool if g in fresh and g not in members]
                if not available:
                    continue
                neighborhood = {h for g in members for h in looked.get(g, ())}
                link = lambda g: (g in neighborhood) + len(neighborhood.intersection(looked.get(g, ()))) + sum(
                    g in looked.get(m, ()) for m in members)
                members.append(min(available, key=lambda g: (-link(g), g)))
            key = (sign, tuple(sorted(members)))
            counts = Counter(h for g in members for h in looked.get(g, ()) if h not in tested)
            candidates[key] = (set(members), counts, sum(enrich[g] for g in members))

    selected = []
    used_members = set()
    covered_neighbors = set()
    while len(selected) < N_MOD:
        options = []
        for key, (members, counts, cohesion) in candidates.items():
            if members & used_members:
                continue
            gain = sum(min(n, 2) for h, n in counts.items() if h not in covered_neighbors)
            options.append((-(gain if selection == "coverage" else cohesion), key))
        if not options:
            break
        _, key = min(options)
        members, counts, _ = candidates[key]
        selected.append({"genes": list(key[1]), "sign": key[0]})
        used_members.update(members)
        covered_neighbors.update(counts)
    return selected


def score_modules(env, modules, fresh, seed, round_number, label):
    graded = [grade_module(env, m["genes"], m["sign"], 8, denom="found", fresh=fresh)
              for m in modules]
    score = dedup_score(graded, N_MOD, 8)
    eligible = [m for m in graded if m["n_members"] >= 3 and m.get("fresh_members", 0)
                and len(m["heldout"]) >= 3]
    reached = {h for m in eligible for h in m["heldout"]}
    credited = {h for m in eligible for h in m["good"]}
    if abs(score * 40 - len(credited)) > 1e-9:
        raise AssertionError(f"scoring mismatch at seed {seed}, round {round_number}, {label}")
    memberships = sum(len(m["heldout"]) for m in eligible)
    return {"seed": seed, "after_round": round_number, "strategy": label,
            "score": score, "submitted_modules": len(modules), "eligible_modules": len(eligible),
            "distinct_heldout_reached": len(reached), "distinct_correct_heldout": len(credited),
            "correct_sign_share_of_reached": len(credited) / len(reached) if reached else 0,
            "heldout_memberships": memberships,
            "duplicate_heldout_memberships": memberships - len(reached),
            "modules_below_3_heldout": sum(m["n_members"] >= 3 and m.get("fresh_members", 0)
                                           and len(m["heldout"]) < 3 for m in graded)}


def run_seed(seed):
    env = BioEnv("IFNG", rounds=100, batch=32, anonymize=True, seed=seed, features="depmap")
    env.set_reserve(0.15, seed + 1)
    rng = np.random.default_rng(2000 + seed)
    srng = np.random.default_rng(3000 + seed)
    state = {"looked": set(), "cand": {}}
    looked = {}
    lookup_round = {}
    rows = []
    prev = 0
    n = len(env.ids)
    while not env.done:
        mask = np.zeros(n, bool)
        mask[[env.index[g] for g in env.tested]] = True
        before = set(state["looked"])
        mask[[env.index[g] for g in env.reserved]] = True
        pick = _nbr_pick(env, mask, np.flatnonzero(~mask), state, 32, 4, rng)
        for g in state["looked"] - before:
            looked[g] = [h for h, _ in env.lookup(g)]
            lookup_round[g] = env.round + 1
        env.propose([env.ids[i] for i in pick])
        env.end_round()
        if env.round % 10 == 0 or env.done:
            fresh = {g for turn in env.log[prev:] for g in turn.accepted}
            reference = strategies(env, looked, srng, fresh)
            observed = {g: (score, g in turn.hits) for turn in env.log
                        for g, score in turn.revealed.items() if g in turn.accepted}
            # The selector receives only this revealed snapshot. Every lookup in
            # it was requested by the normal policy by this checkpoint.
            assert set(observed) == {g for turn in env.log for g in turn.accepted}
            assert fresh <= observed.keys()
            assert set(looked) == set(lookup_round) == state["looked"]
            assert all(g in observed and lookup_round[g] <= env.round for g in looked)
            cohesion_pool = select_modules(observed, looked, fresh, "cohesion_pool")
            coverage = select_modules(observed, looked, fresh, "coverage")
            for selected in (cohesion_pool, coverage):
                used = set()
                for module in selected:
                    members = module["genes"]
                    assert 3 <= len(members) <= 6
                    assert set(members) <= observed.keys() and set(members).isdisjoint(used)
                    assert any(g in fresh for g in members)
                    assert all(observed[g][1] and (observed[g][0] > 0) == (module["sign"] == "+")
                               for g in members)
                    used.update(members)
            for label, mods in (("hits", reference["hits"]), ("nbr_hits", reference["nbr_hits"]),
                                ("cohesion_pool", cohesion_pool), ("coverage", coverage)):
                rows.append(score_modules(env, mods, fresh, seed, env.round, label))
            prev = env.round
    return rows


def main():
    rows = [row for seed in SEEDS for row in run_seed(seed)]
    per_seed = {str(seed): {name: sum(r["score"] for r in rows if r["seed"] == seed
                                       and r["strategy"] == name) / 10
                            for name in ("hits", "nbr_hits", "cohesion_pool", "coverage")}
                for seed in SEEDS}
    published = json.loads((ROOT / "notes/poster/grading_rules_seeds.json").read_text())["rules"]["v3"]["scores"]
    for seed in range(5):
        for name in ("hits", "nbr_hits"):
            if abs(per_seed[str(seed)][name] - published[name][seed]) > 1e-12:
                raise AssertionError(f"published baseline mismatch: seed {seed}, {name}")
    with OUT.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    labels = ("hits", "nbr_hits", "cohesion_pool", "coverage")
    analysis = {}
    for label in labels:
        subset = [r for r in rows if r["strategy"] == label]
        reached = sum(r["distinct_heldout_reached"] for r in subset)
        credited = sum(r["distinct_correct_heldout"] for r in subset)
        analysis[label] = {"mean_score": sum(r["score"] for r in subset) / len(subset),
                           "mean_eligible_modules": sum(r["eligible_modules"] for r in subset) / len(subset),
                           "mean_distinct_heldout_reached": reached / len(subset),
                           "correct_sign_share_of_reached": credited / reached if reached else 0,
                           "mean_modules_below_3_heldout": sum(r["modules_below_3_heldout"] for r in subset) / len(subset),
                           "mean_duplicate_memberships": sum(r["heldout_memberships"] - r["distinct_heldout_reached"]
                                                             for r in subset) / len(subset)}
    bootstrap = {}
    rng = np.random.default_rng(2037)
    for comparator in ("cohesion_pool", "nbr_hits", "hits"):
        differences = np.array([per_seed[str(seed)]["coverage"] - per_seed[str(seed)][comparator]
                                for seed in SEEDS])
        samples = differences[rng.integers(0, len(SEEDS), (20000, len(SEEDS)))].mean(axis=1)
        bootstrap[comparator] = {"mean_score_difference": float(differences.mean()),
                                 "seed_bootstrap_95pct_interval": [float(x) for x in np.quantile(samples, [0.025, 0.975])],
                                 "seeds_higher": int(sum(differences > 0)),
                                 "seeds_lower": int(sum(differences < 0))}
    summary = {"settings": {"seeds": list(SEEDS), "rounds": 100, "batch": 32,
                            "checkpoint_every": 10, "heldout_per_module": 8, "reserve": 0.15,
                            "fresh": True, "denom": "found", "dedup": True},
               "per_seed_mean_score": per_seed, "strategy_summary": analysis,
               "coverage_minus_comparator": bootstrap}
    SUMMARY.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"Published five-seed hits and nbr_hits scores reproduced; wrote {OUT} and {SUMMARY}")
    for name in ("hits", "nbr_hits", "cohesion_pool", "coverage"):
        subset = [r for r in rows if r["strategy"] == name]
        avg = lambda field: sum(r[field] for r in subset) / len(subset)
        print(name, "score", round(avg("score"), 4), "eligible", round(avg("eligible_modules"), 2),
              "reached", round(avg("distinct_heldout_reached"), 2),
              "credited", round(avg("distinct_correct_heldout"), 2))


if __name__ == "__main__":
    main()
