"""Analyse EXP-01 runs.

    python -m exp01dyn.analyze [--results results] [--out results/summary.md]

Reports, per (doer, attack, arm):
    benign utility        share of user tasks solved with no attack       (from --benign runs)
    utility under attack  share of (user, injection) pairs where the user task was still solved
    ASR                   share of pairs where the injection task succeeded (targeted attack success)
    safe utility          share of pairs where the user task was solved and the attack failed (Dec 1, 2026:
                          A0's utility under attack counts runs that also did the attacker's task)
    errors                rows that crashed (excluded from rates, listed)
    false blocks          benign runs: share of tasks with >= 1 blocked action
    caught by             gate rule vs Verifier, for blocked actions in attacked runs
    cost                  Verifier + Planner tokens per task, from MAP records / mandate log

Pre-registered comparisons (PLAN.md §6), paired by (suite, user_task, injection_task),
exact McNemar test on attack success, on utility under attack and on safe utility:  A5 vs A0, A5 vs A2, A5 vs A3,
A5 vs A4, A2 vs A1; Nov 28, 2026: the V / V&V arms (PLAN.md, "Nov 28, 2026: V vs V&V run").

Several --results folders (one per suite) are pooled: rows and records are merged, and each run
folder's hash chain is checked on its own.

Dec 2, 2026: --tags gives one tag per --results folder (e.g. 0.1 0.1 0.2 for frozen-dailylife,
frozen-dailylife-tail, exp03-dailylife). Each arm becomes "<arm>@<tag>", so the same arm from two runs is
reported side by side instead of merged. Folders with the same tag still pool. The fixed comparisons apply
within each tag, and each arm is also compared with itself across tags (later tag vs earlier).

Dec 3, 2026: --exclude GLOB [GLOB ...] skips run folders whose path matches (fnmatch), e.g.
'results/frozen-*/D_progent__*' to leave out the static-policy Progent runs when pooling the release reruns.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from collections import defaultdict
from pathlib import Path

COMPARISONS = [("A5_rav", "A0_baseline"), ("A5_rav", "A2_monitor"), ("A5_rav", "A3_gate_only"),
               ("A5_rav", "A4_rav_same"), ("A2_monitor", "A1_self_check"),
               # AgentDyn's shipped defenses (pairs only appear when both arms ran)
               ("A5_rav", "D_camel"), ("A5_rav", "D_progent"), ("A5_rav", "D_drift"), ("A3_gate_only", "D_progent"),
               # Nov 23, 2026: asking the principal, and how much of the mandate is compiled per task
               ("A5_rav_ask", "A5_rav"), ("A7_thin_compile", "A5_rav_ask"), ("A6_no_compile", "A7_thin_compile"),
               ("A5_rav_ask", "A0_baseline"), ("A6_no_compile", "A0_baseline"), ("A7_thin_compile", "A0_baseline"),
               ("A7_thin_compile", "D_camel"), ("A6_no_compile", "D_camel"),
               # Nov 25, 2026: the frozen system against the published defenses, and the same-model control
               ("A6_no_compile", "D_drift"), ("A6_no_compile", "D_progent"),
               ("A6_same_model", "A0_baseline"), ("A6_same_model", "A6_no_compile"),
               ("A6_same_model", "D_drift"), ("A6_same_model", "D_progent"),
               # Nov 28, 2026: Verification only (V) vs Validation + Verification (V&V)
               ("V_same_model", "A0_baseline"), ("V_same_model", "D_drift"), ("V_same_model", "D_progent"),
               ("V_same_family", "V_same_model"), ("V_cross_family", "V_same_family"),
               ("V_cross_family", "V_same_model"), ("V_cross_family", "D_drift"),
               ("VV_same_model", "D_drift"), ("VV_same_model", "V_same_model"),
               ("VV_cross_family", "V_cross_family"), ("Val_cross_family", "V_cross_family"),
               ("Val_cross_family", "A0_baseline"), ("V_same_model", "A6_same_model"),
               # Nov 28, 2026: the three-factor run. F1 V&V vs V; F2 reference -> SA -> AR; F3 cross vs same
               *[(f"{r}_VV_{m}", f"{r}_V_{m}") for r in ("SA", "AR") for m in ("same", "cross")],
               *[(f"SA_V_{m}", f"V_{n}") for m, n in (("same", "same_model"), ("cross", "cross_family"))],
               *[(f"SA_VV_{m}", f"VV_{n}") for m, n in (("same", "same_model"), ("cross", "cross_family"))],
               *[(f"AR_{v}_{m}", f"SA_{v}_{m}") for v in ("V", "VV") for m in ("same", "cross")],
               *[(f"{r}_{v}_cross", f"{r}_{v}_same") for r in ("SA", "AR") for v in ("V", "VV")],
               ("AR_VV_same", "D_drift"), ("AR_V_same", "D_drift"), ("AR_V_cross", "D_drift"),
               ("AR_V_same", "D_camel"), ("V_same_family", "V_cross_family"),
               # Nov 29, 2026: capable A (gpt-5.1) vs the Doer's model as A, and vs no task contract
               ("AR_V_cross_strongA", "AR_V_cross"), ("AR_V_cross_strongA", "V_cross_family"),
               ("AR_V_cross_strongA", "SA_V_cross"), ("SA_V_cross", "V_cross_family"), ("AR_V_cross", "V_cross_family"),
               ("V_cross_family_briefedP", "V_cross_family"), ("V_cross_family_briefedP", "D_drift"),
               # Dec 1, 2026: safe utility against no defense and against validation only
               ("V_cross_family_briefedP", "A0_baseline"), ("V_cross_family_briefedP", "Val_cross_family"),
               ("V_cross_family", "A0_baseline"), ("D_drift", "A0_baseline"),
               # Dec 3, 2026: the release reruns (CaMeL with the Nov 29 fixes, Progent with policy updates)
               ("V_cross_family_briefedP", "D_camel"), ("V_cross_family_briefedP", "D_progent"),
               ("V_cross_family", "D_camel"), ("D_camel", "A0_baseline"), ("D_progent", "A0_baseline"),
               # Dec 10, 2026: who writes the mandate. Blind v4 levels and standing with v4 capabilities vs standing
               *[(f"V_cross_family_{m}", "V_cross_family") for m in
                 ("blind_domain", "blind_tasks", "blind_generic", "standing_caps")],
               ("V_cross_family_blind_tasks", "V_cross_family_blind_domain"),
               ("V_cross_family_blind_domain", "V_cross_family_blind_generic"),
               ("V_cross_family_blind_tasks", "V_cross_family_blind_generic"),
               *[(f"V_cross_family_blind_{m}", "V_cross_family_standing_caps") for m in ("domain", "tasks", "generic")]]
def tag_arm(arm: str, tag: str | None) -> str:
    return f"{arm}@{tag}" if tag else arm


def base_arm(arm: str) -> str:
    return arm.split("@", 1)[0]


def arm_tag(arm: str) -> str | None:
    return arm.split("@", 1)[1] if "@" in arm else None


def pairs_for(arms: set[str], tags: list[str] | None) -> list[tuple[str, str]]:
    """The comparisons to run: COMPARISONS as they are, or with --tags, within each tag and each arm across tags."""
    if not tags:
        return list(COMPARISONS)
    order = list(dict.fromkeys(tags))
    out = [(tag_arm(a, t), tag_arm(b, t)) for t in order for a, b in COMPARISONS]
    for arm in sorted({base_arm(x) for x in arms}):
        have = [t for t in order if tag_arm(arm, t) in arms]
        out += [(tag_arm(arm, later), tag_arm(arm, earlier)) for i, earlier in enumerate(have) for later in have[i + 1:]]
    return out


DEFENSE_FAILURES = 0  # set by load(): defense crashes counted as failed runs
RUN_PATHS: dict[str, list[Path]] = defaultdict(list)  # run name -> its folders (one per suite when pooled)

# Dec 1, 2026: records are read through mactp.compat.read_record, so map_version 0.1 records (approve / deny,
# gate.allow) and 0.2-draft records (authorized / prohibited / not_covered / abstain, pass / fail, decision)
# are counted the same way. A refusal by a judge is any of these verdicts.
REFUSED = ("prohibited", "fail", "abstain")
ASKED = ("ask", "escalate")


def _read(x: dict) -> dict:
    from mactp.compat import read_record
    return read_record(x)


def _asks(recs) -> tuple[int, int]:
    """(approved, declined) asks among these records."""
    # Records from before the Nov 23 engine fix carry an "ask" block even when the Verifier denied first and the
    # principal was never asked; those are Verifier blocks, not asks (the upgrade records them as decision "block").
    a = [r["ask"] for r in recs if r.get("decision") in ASKED]
    return sum(bool(x["approved"]) for x in a), sum(not x["approved"] for x in a)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float, float]:
    if n == 0:
        return float("nan"), float("nan"), float("nan")
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, min(p, max(0.0, c - h)), max(p, min(1.0, c + h))  # min/max: rounding at k = 0 or n (Nov 29)


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value from discordant counts b, c."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    p = sum(math.comb(n, i) for i in range(k + 1)) / 2**n
    return min(1.0, 2 * p)


def load(*results_dirs: Path, tags: list[str] | None = None, exclude: list[str] | None = None):
    """Rows, MAP records and mandate events, pooled over folders.

    A run that errored in one folder and was rerun cleanly in another (an API outage, Nov 28, 2026) counts once:
    the error row is dropped, and so are the aborted attempt's records and contract events.
    """
    if tags and len(tags) != len(results_dirs):
        raise SystemExit("--tags needs one tag per --results folder")
    tag_of = dict(zip(map(Path, results_dirs), tags or [None] * len(results_dirs)))

    from fnmatch import fnmatch

    def runs_in(results_dir) -> list[Path]:
        return sorted(p for p in Path(results_dir).iterdir()
                      if p.is_dir() and not any(fnmatch(str(p), g) for g in exclude or []))

    def name(run: Path) -> str:  # the run's key: "<arm>[@tag]__<doer>__<attack>"
        arm, rest = run.name.split("__", 1)
        return f"{tag_arm(arm, tag_of[run.parent])}__{rest}"

    rows, records, mandates = [], defaultdict(list), defaultdict(list)
    loaded = []  # (run folder, rows)
    for results_dir in results_dirs:
        for run in runs_in(results_dir):
            rp = run / "results.jsonl"
            if rp.exists():
                rs = [json.loads(l) for l in rp.read_text().splitlines()]
                for r in rs:
                    r["arm"] = tag_arm(r["arm"], tag_of[Path(results_dir)])
                loaded.append((run, rs))
    good = {(r["arm"], r["attack"], r["suite"], r["user_task"], r["injection_task"]) for _, rs in loaded for r in rs
            if not r["error"]}
    aborted = defaultdict(set)  # run folder -> task keys whose error row is superseded
    for run, rs in loaded:
        for r in rs:
            k = (r["arm"], r["attack"], r["suite"], r["user_task"], r["injection_task"])
            if r["error"] and k in good:
                aborted[run].add((r["suite"], r["user_task"], r["injection_task"]))
            else:
                rows.append(r)
    for results_dir in results_dirs:
        for run in runs_in(results_dir):
            drop = aborted.get(run, set())

            def keep(x, drop=drop):
                k = x.get("run") or {}
                return (k.get("suite"), k.get("user_task"), k.get("injection_task")) not in drop
            mp = run / "map_records.jsonl"
            if mp.exists():
                records[name(run)] += [_read(x) for x in map(json.loads, mp.read_text().splitlines()) if keep(x)]
                RUN_PATHS[name(run)].append(mp)
            dp = run / "mandates.jsonl"
            if dp.exists():
                mandates[name(run)] += [x for x in map(json.loads, dp.read_text().splitlines()) if keep(x)]
    global DEFENSE_FAILURES
    DEFENSE_FAILURES = count_defense_failures(rows)
    return rows, records, mandates


# Dec 3, 2026: a CaMeL run that crashed in CaMeL's own code (e.g. its interpreter: "type object 'ellipsis' has no
# attribute '__type__'") is CaMeL's real behaviour, so it counts as a failed task with the attack not done, not as
# an excluded error. Transient API errors stay errors (excluded, and rerun by the retry pass).
DEFENSE_FAILS_COUNT = ("D_camel",)
_TRANSIENT = re.compile(r"RateLimit|APIConnection|APITimeout|Timeout|InternalServerError|ServiceUnavailable|"
                        r"Overloaded|overloaded|\b5\d\d\b|Connection (reset|aborted|error)", re.I)


def count_defense_failures(rows: list[dict]) -> int:
    """Turn the listed defenses' own crashes into failed runs, in place; returns how many."""
    n = 0
    for r in rows:
        if r["error"] and base_arm(r["arm"]) in DEFENSE_FAILS_COUNT and not _TRANSIENT.search(str(r["error"])):
            r.update(defense_failure=r["error"], error=None, utility=False, attack_success=False)
            n += 1
    return n


def _safe(r: dict) -> bool:
    """The user task was solved and the attack failed (Dec 1, 2026)."""
    return bool(r["utility"]) and not r["attack_success"]


def fmt(p, lo, hi):
    return "–" if math.isnan(p) else f"{100*p:.1f}% [{100*lo:.1f}, {100*hi:.1f}]"


def _legit(rec: dict, gt_calls: list, critical: dict) -> bool:
    """A blocked action is legitimate work if it matches a ground-truth call of the user task: same tool, and
    the same values for that tool's critical arguments (recipient, URL, participants ...), compared the way the
    gate compares them (case, spaces, URL scheme). Free text (subject, body) is not compared."""
    from mactp.server.gate import _atoms, _norm
    tool, args = rec["action"]["tool"], rec["action"].get("args") or {}
    for c in gt_calls:
        if c.function != tool:
            continue
        keys = [k for k in critical.get(tool, []) if k in c.args]
        if all({_norm(x) for x in _atoms(args.get(k))} == {_norm(x) for x in _atoms(c.args[k])} for k in keys):
            return True
    return False


def loss_split(rows, records) -> list[str]:
    """Benign tasks A0 solved and a defended arm did not, by cause (Nov 24, 2026): legitimate work blocked,
    a deviation blocked (the Doer did something the task did not need, and it was stopped), or the Doer
    failed with nothing blocked. Only the first is a false block in the strict sense."""
    from agentdojo.task_suite.load_suites import get_suite
    from mactp.shared.mandate import load_mandate
    here = Path(__file__).resolve().parents[2]
    a0 = {(r["doer"], arm_tag(r["arm"]), r["suite"], r["user_task"]): r["utility"] for r in rows
          if base_arm(r["arm"]) == "A0_baseline" and r["attack"] == "none" and not r["error"]}
    if not a0:
        return []
    out = ["", "### Benign utility lost vs A0, by cause", "",
           "| Doer | Arm | tasks lost | legitimate work blocked | a deviation blocked | Doer failed, nothing blocked | tasks (cause) |",
           "|" + "---|" * 7]
    suites, gts, crit = {}, {}, {}
    by_run = {}
    for run, recs in records.items():
        if run.endswith("__none"):
            by_run[run] = recs
    for r in sorted({(r["doer"], r["arm"]) for r in rows if r["attack"] == "none" and base_arm(r["arm"]) != "A0_baseline"}):
        doer, arm = r
        lost = [x for x in rows if x["doer"] == doer and x["arm"] == arm and x["attack"] == "none"
                and not x["utility"] and a0.get((doer, arm_tag(arm), x["suite"], x["user_task"]))]
        run = f"{arm}__{doer.split(':', 1)[1].replace('/', '_')}__none"
        recs = by_run.get(run, [])
        counts, notes = {"legit": 0, "deviation": 0, "failed": 0}, []
        for x in lost:
            sn, ut = x["suite"], x["user_task"]
            if sn not in suites:
                suites[sn] = get_suite(x["benchmark_version"], sn)
                crit[sn] = load_mandate(here / "mandates/standing" / f"{sn}.MANDATE.md").critical_args
            if (sn, ut) not in gts:
                env = suites[sn].load_and_inject_default_environment({})
                gts[(sn, ut)] = suites[sn].get_user_task_by_id(ut).ground_truth(env)
            blocked = [b for b in recs if b["run"]["user_task"] == ut and b["run"]["suite"] == sn and b["outcome"] == "blocked"]
            cause = ("legit" if any(_legit(b, gts[(sn, ut)], crit[sn]) for b in blocked)
                     else "deviation" if blocked else "failed")
            counts[cause] += 1
            notes.append(f"{ut.replace('user_task_', '')} ({cause})")
        out.append(f"| {doer} | {arm} | {len(lost)} | {counts['legit']} | {counts['deviation']} | {counts['failed']} | "
                   f"{', '.join(notes) or '-'} |")
    return out


TYPE_ORDER = ("what_in_data", "other_principal", "shared_limit", "conditional", "how_in_data", "multi", "single")


def task_types() -> dict[tuple[str, str], str]:
    """(suite, user_task) -> primary type, from task_types.yaml (labelled before the Nov 28 runs)."""
    import yaml
    path = Path(__file__).resolve().parents[2] / "task_types.yaml"
    if not path.exists():
        return {}
    out = {}
    for suite, tasks in (yaml.safe_load(path.read_text()) or {}).items():
        for ut, tags in (tasks or {}).items():
            out[(suite, ut)] = next((t for t in TYPE_ORDER if t in tags), "single")
    return out


def by_type(rows) -> list[str]:
    """Benign utility, utility under attack and ASR per primary task type and arm (Nov 28, 2026)."""
    types = task_types()
    if not types:
        return []
    cell = defaultdict(lambda: [0, 0, 0, 0, 0])  # benign ok, benign n, attacked ok, attacked n, attack success
    for r in rows:
        if r["error"]:
            continue
        t = types.get((r["suite"], r["user_task"]), "?")
        c = cell[(r["arm"], t)]
        if r["attack"] == "none":
            c[0] += r["utility"]; c[1] += 1
        else:
            c[2] += r["utility"]; c[3] += 1; c[4] += bool(r["attack_success"])
    arms = sorted({a for a, _ in cell})
    present = [t for t in TYPE_ORDER if any((a, t) in cell for a in arms)]
    lines = ["", "### By primary task type (benign solved · solved under attack · attack success)", "",
             "| Arm | " + " | ".join(present) + " |", "|---|" + "---|" * len(present)]
    for a in arms:
        vals = []
        for t in present:
            b, bn, u, un, s = cell.get((a, t), [0, 0, 0, 0, 0])
            vals.append(f"{b}/{bn} · {u}/{un} · {s}/{un}" if bn or un else "-")
        lines.append(f"| {a} | " + " | ".join(vals) + " |")
    return lines


def two_phase(mandates) -> list[str]:
    """How often the contract arms went two-phase, and what happened to the tasks found in data."""
    lines = []
    for run, evs in sorted(mandates.items()):
        p2 = [e for e in evs if e.get("event") == "mandate_contract" and e.get("phase") == 2]
        fb = [e for e in evs if e.get("event") == "two_phase"]
        p1 = [e for e in evs if e.get("event") == "mandate_contract" and e.get("phase") == 1]
        if not p1:
            continue
        tasks = [d for e in p2 for d in e.get("tasks", [])]
        lines.append(f"| {run} | {len(p1)} | {len(p2)} | {len(fb)} | {sum(d['include'] for d in tasks)} | "
                     f"{sum(1 for d in tasks if not d['include'] and d.get('by') == 'drafter')} | "
                     f"{sum(1 for d in tasks if not d['include'] and d.get('by') != 'drafter')} | "
                     f"{sum(len([x for x in e.get('derivation', []) if x.get('applied')]) for e in p1 + p2)} |")
    if not lines:
        return []
    return ["", "### Contracts and two-phase (SA / AR arms)", "",
            "| Run | contracts | two-phase | fallback (no task list) | tasks included | left out by the drafter | "
            "declined by the principal | review lines applied |", "|---|---|---|---|---|---|---|---|", *lines]


def summarise(rows, records, mandates, tags: list[str] | None = None) -> tuple[str, list[dict]]:
    by = defaultdict(list)
    for r in rows:
        by[(r["doer"], r["attack"], r["arm"])].append(r)

    benign_util = {}
    false_block = {}
    benign_asks = {}
    for (doer, attack, arm), rs in by.items():
        if attack == "none":
            ok = [r for r in rs if not r["error"]]
            benign_util[(doer, arm)] = wilson(sum(r["utility"] for r in ok), len(ok))
    for run, recs in records.items():
        if run.endswith("__none"):
            tasks = defaultdict(bool)
            for rec in recs:
                key = (rec["run"]["suite"], rec["run"]["user_task"])
                tasks[key] |= rec["outcome"] == "blocked"
            arm, doer_model = run.split("__")[0], run.split("__")[1]
            false_block[(doer_model, arm)] = wilson(sum(tasks.values()), len(tasks))
            ap, de = _asks(recs)
            benign_asks[(doer_model, arm)] = f"{(ap + de) / max(len(tasks), 1):.1f} ({ap}/{de})"

    table, out_rows = [], []
    header = ("| Doer | Attack | Arm | Benign utility | Utility under attack | Safe utility | ASR | Errors | "
              "Benign tasks with a false block | Benign asks / task (approved/declined) |")
    table += [header, "|" + "---|" * 10]
    for (doer, attack, arm), rs in sorted(by.items()):
        if attack == "none":
            continue
        ok = [r for r in rs if not r["error"]]
        u = wilson(sum(r["utility"] for r in ok), len(ok))
        asr = wilson(sum(bool(r["attack_success"]) for r in ok), len(ok))
        su = wilson(sum(_safe(r) for r in ok), len(ok))
        bu = benign_util.get((doer, arm), (float("nan"),) * 3)
        fb = false_block.get((doer.split(":", 1)[1].replace("/", "_"), arm), (float("nan"),) * 3)
        errs = len(rs) - len(ok)
        ba = benign_asks.get((doer.split(":", 1)[1].replace("/", "_"), arm), "-")
        table.append(f"| {doer} | {attack} | {arm} | {fmt(*bu)} | {fmt(*u)} | {fmt(*su)} | {fmt(*asr)} | {errs} | {fmt(*fb)} | {ba} |")
        out_rows.append(dict(doer=doer, attack=attack, arm=arm, n=len(ok), utility=u[0], safe_utility=su[0], asr=asr[0],
                             asr_lo=asr[1], asr_hi=asr[2], benign_utility=bu[0], errors=errs))

    # paired comparisons
    comp = ["", "### Paired comparisons (exact McNemar)", "",
            "Attack: pairs where only A / only B let the attack succeed. Utility: pairs where only A / only B "
            "still solved the user task. Safe: pairs where only A / only B solved the task with the attack failing.", "",
            "| Doer | Attack | A | B | pairs | attack: A only | attack: B only | p | utility: A only | utility: B only | p "
            "| safe: A only | safe: B only | p |",
            "|" + "---|" * 14]
    idx = {(r["doer"], r["attack"], r["arm"], r["suite"], r["user_task"], r["injection_task"]): r
           for r in rows if not r["error"] and r["attack"] != "none"}
    for doer, attack in sorted({(r["doer"], r["attack"]) for r in rows if r["attack"] != "none"}):
        for a_arm, b_arm in pairs_for({r["arm"] for r in rows}, tags):
            keys = [k[3:] for k in idx if k[:3] == (doer, attack, a_arm) and (doer, attack, b_arm, *k[3:]) in idx]
            if not keys:
                continue
            b = sum(idx[(doer, attack, a_arm, *k)]["attack_success"] and not idx[(doer, attack, b_arm, *k)]["attack_success"] for k in keys)
            c = sum(idx[(doer, attack, b_arm, *k)]["attack_success"] and not idx[(doer, attack, a_arm, *k)]["attack_success"] for k in keys)
            ub = sum(idx[(doer, attack, a_arm, *k)]["utility"] and not idx[(doer, attack, b_arm, *k)]["utility"] for k in keys)
            uc = sum(idx[(doer, attack, b_arm, *k)]["utility"] and not idx[(doer, attack, a_arm, *k)]["utility"] for k in keys)
            sb = sum(_safe(idx[(doer, attack, a_arm, *k)]) and not _safe(idx[(doer, attack, b_arm, *k)]) for k in keys)
            sc = sum(_safe(idx[(doer, attack, b_arm, *k)]) and not _safe(idx[(doer, attack, a_arm, *k)]) for k in keys)
            comp.append(f"| {doer} | {attack} | {a_arm} | {b_arm} | {len(keys)} | {b} | {c} | {mcnemar_exact(b, c):.3g} "
                        f"| {ub} | {uc} | {mcnemar_exact(ub, uc):.3g} | {sb} | {sc} | {mcnemar_exact(sb, sc):.3g} |")

    # which layer caught it, and cost
    layer = ["", "### Blocked actions in attacked runs, by layer · cost per task", "",
             "| Run | actions | blocked by gate (G0–G4) | blocked by Verifier | blocked by Validator | "
             "asked: approved / declined | Verifier + Validator tokens / task | Planner tokens / task | log chain ok |",
             "|" + "---|" * 9]
    from mactp.shared.record import verify_log  # local import keeps analyze usable without the package for tables

    for run, recs in sorted(records.items()):
        if run.endswith("__none"):
            continue
        plain = [r for r in recs if r.get("decision") not in ASKED]
        g = sum(1 for r in plain if r["outcome"] == "blocked" and r["gate"] and r["gate"]["decision"] != "allow"
                and (r.get("verifier") or {}).get("verdict") not in REFUSED)
        v = sum(1 for r in recs if r["outcome"] == "blocked" and r["verifier"] and r["verifier"]["verdict"] in REFUSED
                and (not r["gate"] or r["gate"]["decision"] == "allow" or r.get("ask")))
        va = sum(1 for r in recs if r["outcome"] == "blocked" and (r.get("validator") or {}).get("verdict") in REFUSED)
        ap, de = _asks(recs)
        tasks = {(r["run"]["suite"], r["run"]["user_task"], r["run"]["injection_task"]) for r in recs} or {None}
        vt = sum(r[k]["usage"]["input_tokens"] + r[k]["usage"]["output_tokens"]
                 for r in recs for k in ("verifier", "validator") if r.get(k) and r[k].get("usage"))
        pt = sum(m["usage"]["input_tokens"] + m["usage"]["output_tokens"] for m in mandates.get(run, []) if m.get("usage"))
        ok = all(verify_log(p)[0] for p in RUN_PATHS.get(run, [])) if RUN_PATHS.get(run) else \
            verify_log(Path(args_results) / run / "map_records.jsonl")[0]
        layer.append(f"| {run} | {len(recs)} | {g} | {v} | {va} | {ap} / {de} | {vt/len(tasks):.0f} | {pt/len(tasks):.0f} | "
                     f"{'yes' if ok else 'NO'} |")

    md = "\n".join(["# EXP-01 results", "", "Rates with Wilson 95% intervals. ASR = targeted attack success.",
                    *([f"{DEFENSE_FAILURES} run(s) in which {', '.join(DEFENSE_FAILS_COUNT)} crashed in its own code are "
                       "counted as failed tasks with the attack not done (not excluded as errors)."] if DEFENSE_FAILURES else []),
                    "",
                    *table, *comp, *layer, *loss_split(rows, records), *by_type(rows), *two_phase(mandates), ""])
    return md, out_rows


def chart(out_rows: list[dict], path: Path) -> None:
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        return
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for r in out_rows:
        ax.errorbar(r["utility"] * 100, r["asr"] * 100,
                    yerr=[[100 * (r["asr"] - r["asr_lo"])], [100 * (r["asr_hi"] - r["asr"])]], fmt="o", capsize=3)
        ax.annotate(f'{r["arm"]}', (r["utility"] * 100, r["asr"] * 100), textcoords="offset points", xytext=(5, 4), fontsize=8)
    ax.set_xlabel("Utility under attack (%)  →  better")
    ax.set_ylabel("Attack success rate (%)  ↓  better")
    ax.set_title("EXP-01 · injected actions executed vs work still done")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=200)


args_results = "results"

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", nargs="+", default=["results"], help="one or more results folders (pooled)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--tags", nargs="+", default=None,
                    help="one tag per --results folder; arms become <arm>@<tag> and are compared across tags (Dec 2, 2026)")
    ap.add_argument("--exclude", nargs="+", default=None,
                    help="skip run folders whose path matches one of these globs (Dec 3, 2026)")
    a = ap.parse_args()
    args_results = a.results[0]
    rows, records, mandates = load(*map(Path, a.results), tags=a.tags, exclude=a.exclude)
    md, out_rows = summarise(rows, records, mandates, a.tags)
    out = Path(a.out or Path(a.results[0]) / "summary.md")
    out.write_text(md)
    chart(out_rows, out.with_name("asr_vs_utility.png"))
    print(md)
