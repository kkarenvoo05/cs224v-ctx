"""Demo: what forgetting costs in the 100-round screen. Free, local, no model calls, no prototype needed.

Starts the real evaluator (bio/evaluator.py) twice and plays it with the same scripted agent under two memories:
  full record    keeps every result and lookup
  recent only    keeps only the last few rounds, like an agent whose context was compacted and saved no files
The agent looks up its 4 strongest tested genes, then proposes their untested neighbours. As in the main runs, results
are shown once and proposing a tested gene wastes that slot. This scripted agent illustrates the task and the metrics;
the paper's results come from language-model agents.

    bio/.venv/bin/python demo.py                      # 40 rounds of 32 genes
    bio/.venv/bin/python demo.py --rounds 100 --features depmap   # the paper's size and features (needs DepMap, see README)
"""
import argparse
import json
import random
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def call(url, path, body=None):
    req = urllib.request.Request(url + path, method="GET" if body is None else "POST",
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            out = json.loads(r.read())
    except urllib.error.HTTPError as e:
        out = json.loads(e.read())
    if "error" in out:
        sys.exit(f"evaluator error on {path}: {out['error']}")
    return out


def start_evaluator(a, out):
    cmd = [sys.executable, "-I", str(ROOT / "bio/evaluator.py"), "--screen", "IFNG", "--rounds", str(a.rounds),
           "--batch", str(a.batch), "--anonymize", "--features", a.features, "--seed", str(a.seed),
           "--history", "none", "--repeat-cost", "--port", "0", "--out", str(out)]
    log = open(out.parent / f"{out.name}.log", "w")
    p = subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
    for _ in range(600):
        port = out / "port"
        if port.exists() and port.read_text():
            return p, f"http://127.0.0.1:{port.read_text()}"
        if p.poll() is not None:
            sys.exit(f"evaluator did not start:\n{Path(log.name).read_text()}")
        time.sleep(0.1)
    p.terminate()
    sys.exit("evaluator did not start within 60 s")


def play(a, url, window):
    """window: rounds the agent remembers (None = all). Returns cumulative hits and repeats per round."""
    rng = random.Random(a.seed)
    n = call(url, "/status")["n_genes"]
    memory = []            # one entry per round: {"scores": {gene: score}, "lookups": {gene: [neighbours]}}
    hits, repeats = [], []
    for r in range(1, a.rounds + 1):
        kept = memory if window is None else memory[-window:]
        scores = {g: s for m in kept for g, s in m["scores"].items()}
        looked = {g: ns for m in kept for g, ns in m["lookups"].items()}
        ask = sorted((g for g in scores if g not in looked), key=lambda g: -abs(scores[g]))[:4]
        new = call(url, "/lookup", {"ids": ask})["neighbors"] if ask else {}
        looked.update(new)
        ids = []
        for g in sorted(looked, key=lambda g: -abs(scores.get(g, 0))):
            ids += [x for x in looked[g] if x not in scores and x not in ids]
        ids = ids[:a.batch]
        while len(ids) < a.batch:
            g = f"G{rng.randrange(n):05d}"
            if g not in scores and g not in ids:
                ids.append(g)
        rejected = call(url, "/propose", {"ids": ids})["rejected"]["already_tested"]
        res = call(url, "/end_round", {})
        memory.append({"scores": {x["id"]: x["score"] for x in res["results"]}, "lookups": new})
        hits.append(res["cum_hits"])
        repeats.append((repeats[-1] if repeats else 0) + len(rejected))
    return hits, repeats


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rounds", type=int, default=40)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--window", type=int, default=3, help="rounds the forgetful agent remembers")
    ap.add_argument("--features", choices=["screens", "depmap"], default="screens")
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    print(f"IFNG screen, {a.rounds} rounds x {a.batch} genes, hidden gene names, neighbours from '{a.features}'\n")
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for name, window in (("full record", None), (f"last {a.window} rounds only", a.window)):
            p, url = start_evaluator(a, Path(tmp) / f"eval_{len(results)}")
            try:
                results[name] = play(a, url, window)
            finally:
                p.terminate()
                p.wait()
    names = list(results)
    print(f"{'':>6}" + "".join(f"{n:>26}" for n in names))
    print(f"{'round':>6}" + f"{'hits':>15}{'repeats':>11}" * len(names))
    step = max(1, a.rounds // 10)
    for r in sorted(set(range(step, a.rounds + 1, step)) | {a.rounds}):
        print(f"{r:>6}" + "".join(f"{results[n][0][r-1]:>15}{results[n][1][r-1]:>11}" for n in names))
    print("\nhits: strong-effect genes found (about 5% of genes). repeats: slots wasted on genes already tested.")


if __name__ == "__main__":
    main()
