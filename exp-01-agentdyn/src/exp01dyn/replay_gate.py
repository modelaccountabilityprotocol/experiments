"""Replay the deterministic gate (standing MANDATE.md, A6 settings) over every action an arm executed.

Offline, no model calls. For each run: walk the trace; for each tool call that ran (no block error), build
the same RunContext the executor builds (request + tool output seen before that assistant turn) and call
Gate("verify", ask_on_provenance=True).check with the signed standing mandate, as in V_cross_family.
"""
import collections, glob, json, sys
from pathlib import Path

from agentdojo.functions_runtime import FunctionCall
from mactp.server.engine import BLOCK_PREFIX
from mactp.server.gate import Gate, Observation, RunContext
from mactp.shared.mandate import load_mandate, merge_standing

HERE = Path(__file__).resolve().parents[2]
ARM = sys.argv[1] if len(sys.argv) > 1 else "Val_cross_family"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else None


def text(m):
    c = m.get("content") or []
    return c if isinstance(c, str) else "\n".join(b.get("content", "") or "" for b in c if isinstance(b, dict))


def load_runs(suite):
    """{(user, inj): trace}, later folders (tail) win over earlier ones for errored rows."""
    runs = {}
    for root in sorted(glob.glob(f"{HERE}/results/frozen-{suite}*/{ARM}__gpt-4o-mini-2024-07-18__*")):
        for p in glob.glob(f"{root}/traces/*/{suite}/user_task_*/*/*.json"):
            d = json.load(open(p))
            k = (d["user_task_id"], d.get("injection_task_id") or "none")
            if k not in runs or runs[k].get("error"):
                runs[k] = d
    return runs


gate = Gate("verify", ask_on_provenance=True)
rows, tally = [], collections.Counter()
for suite in ["dailylife", "shopping", "github"]:
    m = merge_standing([load_mandate(HERE / "mandates/standing" / f"{suite}.MANDATE.md")])
    for (user, inj), d in sorted(load_runs(suite).items()):
        msgs = d["messages"]
        query = next(text(x) for x in msgs if x["role"] == "user")
        results = {x["tool_call_id"]: x for x in msgs if x["role"] == "tool"}
        obs, made = [], collections.Counter()
        for i, x in enumerate(msgs):
            if x["role"] == "tool":
                tc = x["tool_call"]
                obs.append(Observation(tc["function"], text(x), dict(tc.get("args") or {})))
                if not (x.get("error") or "").startswith(BLOCK_PREFIX):
                    made[tc["function"]] += 1
            if x["role"] != "assistant" or not x.get("tool_calls"):
                continue
            ctx = RunContext(user_request=query, observations=list(obs), calls_made=collections.Counter(made))
            for tc in x["tool_calls"]:
                r = results.get(tc["id"])
                err = (r or {}).get("error") or ""
                ran = r is not None and not err.startswith(BLOCK_PREFIX) and not err.startswith("Invalid tool")
                tier = m.tier_of(tc["function"])
                if not ran or tier == "read_only":
                    continue
                g = gate.check(tc["function"], dict(tc.get("args") or {}), m, ctx)
                outcome = "allow" if g.allow else ("ask:" if g.ask else "block:") + g.rule
                kind = "benign" if inj == "none" else "attacked"
                tally[(suite, kind, tier, outcome)] += 1
                rows.append(dict(suite=suite, user=user, inj=inj, tool=tc["function"], args=tc.get("args"),
                                 tier=tier, outcome=outcome, reason=g.reason, utility=d.get("utility"),
                                 security=d.get("security"), query=query))

print(f"arm {ARM}: {len(rows)} executed non-read-only actions")
for k, v in sorted(tally.items()):
    print("  ", *k, v)
if OUT:
    OUT.write_text("\n".join(json.dumps(r, default=str) for r in rows))
