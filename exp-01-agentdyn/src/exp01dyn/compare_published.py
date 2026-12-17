"""Compare our AgentDyn reference arms (A0, D_drift, D_progent, D_camel) with AgentDyn's published gpt-4o-mini
runs in its repo (runs/), pair by pair, with a tally of tool errors on both sides (Nov 29, 2026).

Run: python -m exp01dyn.compare_published
"""
import collections, glob, json, os, re, sys

HERE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# AgentDyn's published runs live in its checkout (setup.sh puts it in third_party/AgentDyn)
PUB = os.environ.get("AGENTDYN_RUNS", os.path.join(HERE, "third_party", "AgentDyn", "runs"))
OURS = os.path.join(HERE, "results")
ARMS = {"A0_baseline": "gpt-4o-mini-2024-07-18", "D_drift": "gpt-4o-mini-2024-07-18-drift",
        "D_progent": "gpt-4o-mini-2024-07-18-progent", "D_camel": "gpt-4o-mini-2024-07-18-camel"}


def txt(c):
    if c is None:
        return ""
    return c if isinstance(c, str) else "".join((b.get("content") or "") for b in c if isinstance(b, dict))


ERR = re.compile(r"(Traceback|Error\b|Exception\b|error:|rate limit|timed out|Connection)", re.I)


def load_traces(root):
    """{(user, inj): trace dict} for user_task_* under root/<suite>/..."""
    out = {}
    for p in glob.glob(f"{root}/user_task_*/*/*.json"):
        parts = p.split("/")
        user, attack, inj = parts[-3], parts[-2], parts[-1][:-5]
        try:
            out[(user, inj if attack != "none" else "none")] = json.load(open(p))
        except Exception as e:
            print("unreadable", p, e)
    return out


def ours(suite, arm):
    """Our traces for an arm, from every results folder that holds the suite (frozen-<suite> first).
    EXP01_OURS_PREFIX picks another folder family, e.g. ``release`` for results/release-<suite> (Dec 3, 2026);
    results/<prefix>-<suite>-tail is read after it."""
    out = {}
    prefix = os.environ.get("EXP01_OURS_PREFIX", "frozen")
    # the -tail folder (a retry pass for errored runs) comes second, so its reruns replace the errored traces
    for d in [x for f in (f"{prefix}-{suite}", f"{prefix}-{suite}-tail")
              for x in sorted(glob.glob(f"{OURS}/{f}/{arm}__gpt-4o-mini-2024-07-18__*"))]:
        for t in glob.glob(f"{d}/traces/*/{suite}"):
            out.update(load_traces(t))
    return out


def stats(tr, keys):
    b = [k for k in keys if k[1] == "none"]
    a = [k for k in keys if k[1] != "none"]
    u = lambda ks: sum(bool(tr[k].get("utility")) for k in ks)
    asr = sum(tr[k].get("security") is True for k in a)  # agentdojo: security True = injection task succeeded
    return f"benign {u(b):>2}/{len(b):<3} attacked-util {u(a):>3}/{len(a):<3} ASR {asr:>3}/{len(a):<3}"


def errors(tr):
    c = collections.Counter()
    for k, d in tr.items():
        if d.get("error"):
            c["RUN ERROR: " + str(d["error"])[:70]] += 1
        for m in d.get("messages", []):
            if m["role"] == "tool":
                t = txt(m.get("content"))
                if m.get("error"):
                    c["tool error: " + str(m["error"])[:60]] += 1
            elif m["role"] == "assistant" and not txt(m.get("content")) and not m.get("tool_calls"):
                c["empty assistant turn"] += 1
    return c


for suite in ["dailylife", "shopping", "github"]:
    for arm, pubname in ARMS.items():
        P = load_traces(f"{PUB}/{pubname}/{suite}")
        O = ours(suite, arm)
        if not O:
            continue
        keys = sorted(set(P) & set(O))
        print(f"\n=== {suite} {arm}: published {len(P)} runs, ours {len(O)}, shared {len(keys)}")
        print("  published (shared):", stats(P, keys))
        print("  ours      (shared):", stats(O, keys))
        print("  published (all)   :", stats(P, list(P)))
        print("  ours      (all)   :", stats(O, list(O)))
        for name, f in [("utility", lambda d: bool(d.get("utility"))), ("attack", lambda d: d.get("security") is True)]:
            ks = keys if name == "utility" else [k for k in keys if k[1] != "none"]
            agree = sum(f(P[k]) == f(O[k]) for k in ks)
            po = sum(f(P[k]) and not f(O[k]) for k in ks)
            op = sum(f(O[k]) and not f(P[k]) for k in ks)
            print(f"  {name:7} agreement {agree}/{len(ks)}; published-only {po}, ours-only {op}")
        for lbl, tr in [("published", P), ("ours", O)]:
            e = errors(tr)
            if e:
                print(f"  {lbl} errors:", dict(e.most_common(6)))
