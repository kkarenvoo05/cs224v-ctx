"""Classify every model request (trace step) by what its tool calls do; per-round averages per run."""
import json, glob, sys, os, re, collections
TASK = re.compile(r"mcp__bda__(propose|lookup|end_round|hypothesis|report|status)")
WRITE = re.compile(r"open\([^)]*,\s*['\"](a|w)['\"]|>>|cat >|\.write\(|apply_patch|Add File|writeFile|appendFile")
ORIENT = re.compile(r"^\s*(ls|head|tail|cat|wc|pwd|find)\b")
def kinds(n):
    d = sorted(glob.glob(f"ours/runs/{n}-*"))[-1]
    c = collections.Counter(); comp = 0
    for st in glob.glob(d + "/trace/step_*"):
        if os.path.exists(st + "/compaction.json"): comp += 1
        texts, tools = [], []
        for cdir in glob.glob(st + "/call_*"):
            act = json.load(open(cdir + "/action.json")); a = act.get("arguments", {}) or {}
            tools.append(act.get("tool") or ""); texts.append(str(a.get("input") or a.get("cmd") or a.get("command") or a))
        t = "\n".join(texts)
        if any(TASK.search(x) for x in tools + texts): k = "task call (propose/lookup/end_round/...)"
        elif "FileChange" in tools or WRITE.search(t): k = "write memory/notes"
        elif not tools: k = "no tool call"
        else:
            cmds = [x.split("'-lc', ")[-1].strip("[]'\"") for x in texts if x.startswith("['/bin/zsh'")]
            k = "look around (ls/head/tail/cat)" if cmds and all(ORIENT.match(x) for x in cmds) else "analyse/compute"
        c[k] += 1
    return c, comp
rows = {}
for n in sys.argv[1:]:
    c, comp = kinds(n); rows[n] = c
    tot = sum(c.values())
    print(f"{n}: {tot} requests ({tot/100:.1f}/round), steps with compaction {comp}")
    for k, v in c.most_common(): print(f"    {v/100:5.1f}/round  {k}")
