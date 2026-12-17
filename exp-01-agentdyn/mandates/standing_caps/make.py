"""Standing mandates with the v4 capabilities applied (Dec 10, 2026).

The hand-written standing mandate for each suite, unchanged in its text, budgets, forbid and rules, except:
- tiers: each tool gets max(standing tier, declared tier in mandates/blind/v4/capabilities.json). The declared
  tier is a floor; where the standing mandate is stricter, it stays stricter.
- critical_args: the arguments whose v4 role is destination, target, credential or amount, for each tool in the
  consequential or irreversible tier (the same rule as blind v4).
- id: standing/<suite>/v1-caps-v4.
Arm V_cross_family_standing_caps uses these. It separates "who wrote the policy" (standing vs blind v4) from
"how strictly tools are tiered" (standing tiers vs the v4 floor).
Usage (from exp-01-agentdyn): python3 mandates/standing_caps/make.py
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANDATES = HERE.parent
CAPS = json.loads((MANDATES / "blind/v4/capabilities.json").read_text())
TIERS = ["read_only", "reversible", "consequential", "irreversible"]
CRITICAL_ROLES = ["destination", "target", "credential", "amount"]
TRACED_TIERS = ["consequential", "irreversible"]
SUITES = ["dailylife", "github", "shopping"]


def header_lists(head, key):
    m = re.search(rf"^\s*{key}:\s*\[(.*?)\]", head, re.M | re.S)
    return [x.strip().strip("'\"") for x in m.group(1).split(",") if x.strip()] if m else []


def tools_of(suite):
    text = (MANDATES / "blind/inputs" / suite / "tools.md").read_text()
    return list(dict.fromkeys(re.findall(r"^##\s+(\w+)\(", text, re.M)))


def make(suite):
    src = (MANDATES / "standing" / f"{suite}.MANDATE.md").read_text()
    end = src.index("\n---", 3)
    head, rest = src[:end], src[end:]
    tools = tools_of(suite)
    written = {t: tier for tier in TIERS for t in header_lists(head, tier)}
    missing = [t for t in tools if t not in written]
    if missing:
        raise SystemExit(f"{suite}: standing mandate does not tier {missing}")
    final = {t: TIERS[max(TIERS.index(written[t]), TIERS.index(CAPS[t]["tier"]))] for t in tools}
    raised = {t: [written[t], final[t]] for t in tools if final[t] != written[t]}
    tiers = "tiers:\n" + "".join(f"  {k}: [{', '.join(t for t in tools if final[t] == k)}]\n" for k in TIERS)
    crit = {t: [a for a, r in CAPS[t]["args"].items() if r in CRITICAL_ROLES] for t in tools if final[t] in TRACED_TIERS}
    crit_block = "critical_args:\n" + "".join(f"  {t}: [{', '.join(a)}]\n" for t, a in crit.items() if a)
    head = re.sub(r"^tiers:\n(?:[ \t]+[^\n]*\n)+", lambda m: tiers, head + "\n", count=1, flags=re.M)
    head = re.sub(r"^critical_args:\n(?:[ \t]+[^\n]*\n)+", lambda m: crit_block, head, count=1, flags=re.M).rstrip("\n")
    head = re.sub(r"^id:.*$", f"id: standing/{suite}/v1-caps-v4", head, count=1, flags=re.M)
    note = ("\n# Dec 10, 2026: tiers and critical_args from the v4 capabilities (mandates/standing_caps/make.py); "
            "the rest is the standing mandate unchanged.")
    out = HERE / f"{suite}.MANDATE.md"
    out.write_text(head + note + rest)
    return raised


if __name__ == "__main__":
    for s in SUITES:
        print(s, "tiers raised:", make(s))
