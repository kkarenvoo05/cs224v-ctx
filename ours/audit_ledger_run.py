#!/usr/bin/env python3
"""Check a required-ledger run against the evaluator and print trace events."""

import argparse
import collections
import glob
import json
from pathlib import Path


def load_json(path):
    with open(path) as stream:
        return json.load(stream)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", help="Evaluator name, e.g. ledger_base_r1")
    parser.add_argument("--trace", action="store_true", help="Print ledger and round tool calls")
    args = parser.parse_args()

    evaluation = load_json(Path("ours/evals") / args.name / "run.json")
    runs = sorted(glob.glob(f"ours/runs/{args.name}-*"))
    if len(runs) != 1:
        raise SystemExit(f"Expected one run directory for {args.name}, found {len(runs)}")
    run = Path(runs[0])
    ledger_path = run / "workspace/tested_ledger.jsonl"
    ledger = [json.loads(line) for line in ledger_path.read_text().splitlines() if line.strip()]
    expected = {}
    for round_data in evaluation["rounds"]:
        round_number = round_data["round"] + 1
        for gene in round_data["accepted"]:
            expected[gene] = (
                round_number,
                round_data["revealed"][gene],
                gene in round_data["hits"],
            )

    counts = collections.Counter(row.get("id", row.get("gene_id")) for row in ledger)
    missing = sorted(set(expected) - counts.keys())
    extra = sorted(counts.keys() - set(expected))
    duplicate = sorted(gene for gene, count in counts.items() if count > 1)
    wrong = []
    for row in ledger:
        gene = row.get("id", row.get("gene_id"))
        if gene not in expected:
            continue
        round_number, score, hit = expected[gene]
        if (
            row.get("round") != round_number
            or row.get("hit") != hit
            or abs(float(row.get("score", float("nan"))) - score) > 0.001
        ):
            wrong.append(gene)

    totals = evaluation["totals"]
    print(f"status={evaluation['status']} rounds={totals['rounds']} tested={totals['tested']}")
    print(f"hits={totals['cum_hits']} repeats={totals['repeats']} invalid={totals['invalid']}")
    print(f"ledger_rows={len(ledger)} missing={len(missing)} extra={len(extra)} duplicate={len(duplicate)} wrong={len(wrong)}")
    if missing or extra or duplicate or wrong:
        print(f"examples: missing={missing[:5]} extra={extra[:5]} duplicate={duplicate[:5]} wrong={wrong[:5]}")
    print(f"reports={len(evaluation.get('reports', []))} hypotheses={len(evaluation.get('hypotheses', []))}")

    if args.trace:
        events = []
        for action_path in (run / "trace").glob("step_*/call_*/action.json"):
            action = load_json(action_path)
            tool = action["tool"]
            arguments = action.get("arguments", {})
            command = arguments.get("cmd", "")
            if isinstance(command, list):
                command = " ".join(command)
            if tool in {"mcp__bda__propose", "mcp__bda__end_round"}:
                label = tool.rsplit("__", 1)[-1]
            elif tool == "exec_command" and "tested_ledger.jsonl" in command:
                label = command.replace("\n", " ")[:160]
            else:
                continue
            meta = load_json(action_path.with_name("meta.json"))
            events.append((meta["timestamp"], label))
        for timestamp, label in sorted(events):
            print(timestamp, label)

    if missing or extra or duplicate or wrong:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
