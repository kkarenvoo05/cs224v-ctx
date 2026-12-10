"""Effect size, intervals and seeds needed for the hits comparison (no model calls).
    bio/.venv/bin/python -I ours/power_hits.py
Runs are unpaired: each run draws its own secret seed, so 'seed k' of the two arms is not the same instance."""
import json
import numpy as np
from statistics import NormalDist

Z = NormalDist().inv_cdf
T975_10, T95_10 = 2.228, 1.812   # t quantiles (df 10); no scipy in the project venv

ARMS = {"Prototype": [f"hyp_ours_s{k}" for k in range(3)] + ["v3_ours_s0", "v3_ours_s1", "v3_ours_s2_r2"],
        "Plain Codex": [f"hyp_base_s{k}" for k in range(3)] + [f"v3_base_s{k}" for k in range(3)]}
hits = {a: np.array([json.load(open(f"ours/evals/{n}/run.json"))["rounds"][-1]["cum_hits"] for n in ns], float)
        for a, ns in ARMS.items()}
p, b = hits["Prototype"], hits["Plain Codex"]
d = p.mean() - b.mean()
sp = np.sqrt(((len(p) - 1) * p.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(p) + len(b) - 2))
se = np.sqrt(p.var(ddof=1) / len(p) + b.var(ddof=1) / len(b))
ci = d + np.array([-1, 1]) * T975_10 * se
rng = np.random.default_rng(0)
boot = [rng.choice(p, len(p)).mean() - rng.choice(b, len(b)).mean() for _ in range(20000)]
print("hits", {a: v.astype(int).tolist() for a, v in hits.items()})
print(f"means {p.mean():.1f} vs {b.mean():.1f}; diff {d:+.1f} ({100*d/b.mean():+.1f}%); SD {p.std(ddof=1):.1f} / {b.std(ddof=1):.1f}")
print(f"Cohen's d {d/sp:.2f}; Welch t {d/se:.2f}")
print(f"95% CI of diff: t (df~10) [{ci[0]:+.1f}, {ci[1]:+.1f}]; bootstrap [{np.percentile(boot,2.5):+.1f}, {np.percentile(boot,97.5):+.1f}]")
for eff, lab in ((d, "observed"), (5, "5 hits"), (10, "10 hits"), (20, "20 hits")):
    n = 2 * (sp * (Z(0.95) + Z(0.8)) / eff) ** 2
    print(f"runs per arm for 80% power at diff = {eff:.1f} ({lab}): {int(np.ceil(n))}")
sim = rng.normal(0, sp, (50000, 2, 6)); sim[:, 0] += d
t = (sim[:, 0].mean(1) - sim[:, 1].mean(1)) / np.sqrt((sim[:, 0].var(1, ddof=1) + sim[:, 1].var(1, ddof=1)) / 6)
print(f"power with 6 per arm at the observed effect (simulated, one-sided 0.05): {(t > T95_10).mean():.2f}")
