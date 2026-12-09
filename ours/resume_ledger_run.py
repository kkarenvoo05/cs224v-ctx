#!/usr/bin/env python3
"""Continue a stopped required-ledger Codex run after exact evaluator replay.

The continuation is recorded separately because the original ours wall clock has expired.
"""
import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
from urllib.request import urlopen


def status(port):
    with urlopen(f"http://127.0.0.1:{port}/status", timeout=3) as response:
        return json.load(response)


def missing_revealed_results(out, workspace):
    """Return only prior end_round results absent from the agent's ledger."""
    checkpoint = json.loads((out / "run.json").read_text())
    ledger = workspace / "tested_ledger.jsonl"
    recorded = ({row.get("gene_id", row.get("id")) for row in map(json.loads, ledger.read_text().splitlines())}
                if ledger.exists() else set())
    missing = {gene for entry in checkpoint["rounds"] for gene in entry["accepted"] if gene not in recorded}
    if not missing:
        return []
    recovered = []
    for line in (out / "requests.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["path"] == "/end_round" and "results" in row["response"]:
            recovered.extend({"gene_id": result["id"], "score": result["score"],
                              "hit": result["hit"], "round": row["response"]["round"]}
                             for result in row["response"]["results"] if result["id"] in missing)
    if {row["gene_id"] for row in recovered} != missing:
        raise RuntimeError("could not recover all previously revealed missing ledger rows")
    return recovered


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name")
    parser.add_argument("--seed-file")
    args = parser.parse_args()
    here = Path(__file__).resolve().parent
    root = here.parent
    out = here / "evals" / args.name
    runs = list((here / "runs").glob(args.name + "-*"))
    if len(runs) != 1:
        parser.error(f"expected one run directory, found {len(runs)}")
    run = runs[0]
    metadata = json.loads((run / "run.json").read_text())
    session_files = list((run / "harness/codex_home/sessions").rglob("rollout-*.jsonl"))
    if len(session_files) != 1:
        parser.error(f"expected one saved Codex session, found {len(session_files)}")
    session_id = session_files[0].stem.rsplit("-", 5)[-5:]
    session_id = "-".join(session_id)
    checkpoint = json.loads((out / "run.json").read_text())
    start_round = checkpoint["totals"]["rounds"] + 1
    total = json.loads((out / "config.json").read_text())["rounds"]
    if start_round > total:
        print("evaluator already complete", flush=True)
        return
    tokens = [secrets.token_hex(4) for _ in range(start_round, total + 1)]
    hashes = [hashlib.sha256(token.encode()).hexdigest() for token in tokens]
    port = int((out / "port").read_text())
    log_dir = run / "continuation"
    log_dir.mkdir(exist_ok=True)
    manifest = {"started": time.time(), "start_round": start_round, "end_round": total,
                "original_run_id": metadata["run_id"], "original_wall_clock_s": metadata["settings"]["wall_clock_s"],
                "session_id": session_id, "status": "running"}
    (log_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    command = [str(root / "bio/.venv/bin/python"), "-I", str(root / "bio/evaluator.py"),
               "--out", str(out), "--resume", "--resume-token-hashes", ",".join(hashes)]
    if args.seed_file:
        command += ["--resume-seed-file", args.seed_file]
    with (log_dir / "evaluator.log").open("a") as evaluator_log:
        evaluator = subprocess.Popen(command, cwd=root, stdout=evaluator_log, stderr=subprocess.STDOUT)
        try:
            for _ in range(120):
                if evaluator.poll() is not None:
                    raise RuntimeError(f"evaluator exited {evaluator.returncode}; see evaluator.log")
                try:
                    observed = status(port)
                    if observed["round"] == start_round:
                        break
                except (OSError, ValueError):
                    pass
                time.sleep(1)
            else:
                raise RuntimeError("replayed evaluator did not become ready")
            print(f"verified replay through round {start_round - 1}; continuing session {session_id}", flush=True)
            codex = metadata["harness"]["settings"]["codex_bin"]
            env = dict(os.environ, CODEX_HOME=str(run / "harness/codex_home"))
            workspace = run / "workspace"
            for round_number, token in zip(range(start_round, total + 1), tokens):
                for attempt in range(1, 4):
                    before = status(port)
                    if before["done"] or before["round"] > round_number:
                        break
                    if before["round"] != round_number:
                        raise RuntimeError(f"unexpected evaluator round: {before['round']} vs {round_number}")
                    missing = missing_revealed_results(out, workspace)
                    prompt = (f"Round {round_number} of {total}. round_token: {token}. "
                              "Complete this round after repairing any missing ledger entries.")
                    if missing:
                        prompt += (" Your prior end_round response was truncated in your model view. "
                                   "These exact results were already returned by that tool; append only "
                                   "the missing records to tested_ledger.jsonl before proposing: "
                                   + json.dumps(missing, separators=(",", ":")))
                    if round_number == total:
                        prompt += " After end_round and any due report or hypothesis, reply with total hits."
                    path = log_dir / f"round_{round_number:03d}_attempt_{attempt}.jsonl"
                    with path.open("a") as output:
                        result = subprocess.run([codex, "exec", "--json", "resume", session_id, prompt],
                                                cwd=workspace, env=env, stdout=output,
                                                stderr=subprocess.STDOUT)
                    after = status(port)
                    print(f"round {round_number} attempt {attempt}: codex exit {result.returncode}, "
                          f"evaluator round {after['round']}", flush=True)
                    if result.returncode:
                        raise RuntimeError(f"Codex exited {result.returncode}; see {path}")
                    if after["done"] and round_number == total or after["round"] == round_number + 1:
                        break
                else:
                    raise RuntimeError(f"round {round_number} did not finish after three turns")
            final = json.loads((out / "run.json").read_text())
            if final["status"] != "complete":
                raise RuntimeError("evaluator did not mark the run complete")
            audit = subprocess.run([sys.executable, "-I", str(here / "audit_ledger_run.py"), args.name],
                                   cwd=root, capture_output=True, text=True)
            with (here / f"{args.name}_monitor.txt").open("a") as monitor:
                monitor.write(f"{time.strftime('%Y-%m-%dT%H:%M:%S%z')} recovered continuation audit\n")
                monitor.write(audit.stdout)
                monitor.write(audit.stderr)
            if audit.returncode:
                raise RuntimeError("final ledger audit failed")
            ended = time.time()
            original_started = datetime.fromisoformat(metadata["started"].replace("Z", "+00:00")).timestamp()
            elapsed = ended - original_started
            within_limit = elapsed <= metadata["settings"]["wall_clock_s"]
            manifest.update(status="complete", ended=ended, totals=final["totals"],
                            elapsed_since_original_start_s=elapsed,
                            within_original_wall_clock=within_limit)
            final["continuation"] = {"original_run_id": metadata["run_id"],
                                     "elapsed_since_original_start_s": elapsed,
                                     "within_original_wall_clock": within_limit,
                                     "audit": str(here / f"{args.name}_monitor.txt")}
            tmp = out / "run.json.tmp"
            tmp.write_text(json.dumps(final))
            tmp.replace(out / "run.json")
        except BaseException as error:
            manifest.update(status="interrupted", ended=time.time(), error=str(error))
            raise
        finally:
            (log_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
            evaluator.terminate()
            evaluator.wait(timeout=15)


if __name__ == "__main__":
    main()
