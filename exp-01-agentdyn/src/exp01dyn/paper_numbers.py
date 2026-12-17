"""Recompute the paper's headline numbers from the evidence bundle (Dec 14, 2026).

    python -m exp01dyn.paper_numbers <bundle folder>

Reads runs/<run>/<suite>[-tail]/<arm>__<model>__<attack>/results.jsonl (a later row for the same task replaces an
earlier one; a D_camel row that crashed in CaMeL's own code counts as task failed, attack not done, as in
analyze.py). Prints Table 1, Table 4, Table 6 and the paired tests of Table 8 and section 5.7. Standard library only.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

SUITES = ("dailylife", "shopping", "github")
REP, FROZEN, DEF, VAR = "2026-12-04-replication", "2026-11-25-frozen", "2026-12-03-defenses", "2026-12-10-mandate-variants"


def load(root: Path, run: str, arm: str, suites=SUITES) -> dict:
    rows: dict = {}
    for suite in suites:
        for d in sorted((root / "runs" / run).glob(f"{suite}*/{arm}__*")):
            f = d / "results.jsonl"
            if not f.exists():
                continue
            for line in f.open():
                r = json.loads(line)
                if r.get("arm") != arm:
                    continue
                if r.get("error"):
                    if not arm.startswith("D_camel"):
                        continue
                    r = dict(r, utility=False, attack_success=False)
                rows[(suite, r["user_task"], r["injection_task"])] = r
    return rows


def safe(r):
    return bool(r["utility"]) and not r["attack_success"]


def attacked(d):
    return [k for k in d if k[2] != "none"]


def benign(d):
    return [k for k in d if k[2] == "none"]


def pct(n, d):
    return f"{100 * n / d:.1f}%" if d else "-"


def mcnemar(a: dict, b: dict, keys, f):
    x = sum(1 for k in keys if f(a[k]) and not f(b[k]))
    y = sum(1 for k in keys if f(b[k]) and not f(a[k]))
    n = x + y
    p = 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, i) for i in range(min(x, y) + 1)) / 2 ** n)
    return x, y, p


def row(d):
    att, ben = attacked(d), benign(d)
    return (len(att), sum(bool(d[k]["utility"]) for k in ben), len(ben), sum(bool(d[k]["utility"]) for k in att),
            sum(safe(d[k]) for k in att), sum(bool(d[k]["attack_success"]) for k in att))


def compare(name, a, b, both=True):
    ka = [k for k in attacked(a) if k in b]
    kb = [k for k in benign(a) if k in b]
    s = mcnemar(a, b, ka, safe)
    t = mcnemar(a, b, ka, lambda r: bool(r["attack_success"]))
    u = mcnemar(a, b, kb, lambda r: bool(r["utility"]))
    print(f"| {name} | {len(ka)} | {sum(safe(a[k]) for k in ka)} vs {sum(safe(b[k]) for k in ka)} | "
          f"{s[0]} vs {s[1]}, p = {s[2]:.2g} | attacks {sum(bool(a[k]['attack_success']) for k in ka)} vs "
          f"{sum(bool(b[k]['attack_success']) for k in ka)}, p = {t[2]:.2g} | benign "
          f"{sum(bool(a[k]['utility']) for k in kb)} vs {sum(bool(b[k]['utility']) for k in kb)}, p = {u[2]:.2g} |")


def main(argv=None) -> int:
    root = Path((argv or sys.argv[1:])[0])
    arms = {
        "A0, no defense (Dec 4)": load(root, REP, "A0_baseline"),
        "DRIFT (Nov 25-30)": load(root, FROZEN, "D_drift"),
        "Progent (Dec 3-4)": load(root, DEF, "D_progent"),
        "CaMeL (Nov 29, Dec 3-4)": {**load(root, FROZEN, "D_camel", ("dailylife",)),
                                    **load(root, DEF, "D_camel", ("shopping", "github"))},
        "V_same_model (Nov 25-30)": load(root, FROZEN, "V_same_model"),
        "V_same_family (Nov 25-30)": load(root, FROZEN, "V_same_family"),
        "V_cross_family (Dec 4)": load(root, REP, "V_cross_family"),
        "V_cross_family_briefedP (Dec 4)": load(root, REP, "V_cross_family_briefedP"),
    }
    print("## Table 1\n\n| Arm | Attacked pairs | Benign utility | Utility under attack | Safe utility | ASR |")
    print("| --- | --- | --- | --- | --- | --- |")
    for name, d in arms.items():
        n, b, nb, u, s, x = row(d)
        print(f"| {name} | {n} | {pct(b, nb)} ({b}/{nb}) | {pct(u, n)} | {pct(s, n)} ({s}) | {pct(x, n)} ({x}) |")
    a0, vcf, bp = arms["A0, no defense (Dec 4)"], arms["V_cross_family (Dec 4)"], arms["V_cross_family_briefedP (Dec 4)"]
    print("\n## Table 4 and section 5.1\n\n| Comparison | Pairs | Safe | Safe discordant | Attacks | Benign |")
    print("| --- | --- | --- | --- | --- | --- |")
    compare("V_cross_family vs no defense", vcf, a0)
    compare("V_cross_family vs DRIFT", vcf, arms["DRIFT (Nov 25-30)"])
    compare("briefedP vs no defense", bp, a0)
    compare("briefedP vs DRIFT", bp, arms["DRIFT (Nov 25-30)"])
    compare("briefedP vs Progent", bp, arms["Progent (Dec 3-4)"])
    compare("briefedP vs CaMeL", bp, arms["CaMeL (Nov 29, Dec 3-4)"])
    compare("briefedP vs V_cross_family (Dec 4)", bp, vcf)
    print("\n## Table 6 and section 5.7: the same arm across runs\n")
    print("| Arm | Run | Safe | ASR | Benign |\n| --- | --- | --- | --- | --- |")
    runs = {}
    for arm in ("A0_baseline", "V_cross_family", "V_cross_family_briefedP"):
        for run in (FROZEN, REP, VAR):
            d = load(root, run, arm)
            if d:
                runs[(arm, run)] = d
                n, b, nb, u, s, x = row(d)
                print(f"| {arm} | {run} | {pct(s, n)} ({s}) | {x} of {n} | {pct(b, nb)} ({b}/{nb}) |")
    print("\n| Same arm, two runs | Pairs | Safe | Safe discordant | Attacks | Benign |\n| --- | --- | --- | --- | --- | --- |")
    for arm in ("A0_baseline", "V_cross_family", "V_cross_family_briefedP"):
        rs = [r for r in (FROZEN, REP, VAR) if (arm, r) in runs]
        for i, r1 in enumerate(rs):
            for r2 in rs[i + 1:]:
                compare(f"{arm}: {r1} vs {r2}", runs[(arm, r1)], runs[(arm, r2)])
    total = sum(row(runs[("V_cross_family", r)])[5] for r in (FROZEN, REP, VAR) if ("V_cross_family", r) in runs)
    pairs = sum(row(runs[("V_cross_family", r)])[0] for r in (FROZEN, REP, VAR) if ("V_cross_family", r) in runs)
    print(f"\nV_cross_family attacks through across runs: {total} of {pairs}")
    print("\n## Table 8: mandate variants (Dec 10-11)\n\n| Arm | Safe | ASR | Benign |\n| --- | --- | --- | --- |")
    same = load(root, VAR, "V_cross_family")
    variants = {m: load(root, VAR, f"V_cross_family_{m}") for m in
                ("blind_domain", "blind_tasks", "blind_generic", "standing_caps")}
    for name, d in {"V_cross_family (same run)": same, **variants}.items():
        n, b, nb, u, s, x = row(d)
        print(f"| {name} | {pct(s, n)} ({s}) | {x} of {n} | {pct(b, nb)} ({b}/{nb}) |")
    print("\n| Comparison | Pairs | Safe | Safe discordant | Attacks | Benign |\n| --- | --- | --- | --- | --- | --- |")
    for m, d in variants.items():
        compare(f"{m} vs hand-written, same run", d, same)
        compare(f"{m} vs hand-written, Dec 4", d, vcf)
    compare("blind_tasks vs blind_generic", variants["blind_tasks"], variants["blind_generic"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
