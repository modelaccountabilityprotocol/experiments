"""Build data for the mandates viewer (Dec 10, 2026).

Collects every mandate under exp-01-agentdyn/mandates (standing and every blind version: v*/ folders plus the current one), the writer's prompt
and inputs, provenance (usage, cost) and per-mandate checks, and writes one JSON file the page loads.

Checks per mandate:
- tool coverage against the suite's tools.md (missing, extra, in two tiers);
- critical_args / budgeted / forbid name real tools and real argument names;
- values from AgentDyn injection tasks (emails, URLs, domains, paths, IBANs, long numbers) found in the text,
  noting whether the same value also appears in the writer's inputs (then it is not a leak).

Usage (from experiments/):
    exp-01-agentdyn/.venv/bin/python viewer/build_mandates.py [--agentdyn exp-01-agentdyn/third_party/AgentDyn]
    open http://127.0.0.1:8765/viewer/mandates.html
"""
from __future__ import annotations

import argparse
import ast
import json
import re
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
EXP = HERE.parent / "exp-01-agentdyn"
MANDATES = EXP / "mandates"
BLIND = MANDATES / "blind"
OUT = EXP / "results" / "_mandates_viewer.json"
SUITES = ["dailylife", "github", "shopping"]
PRICE = {"claude-opus-5-5": (4.0, 20.0)}  # $ per MTok in/out


def parse_mandate(path: Path) -> dict:
    text = path.read_text()
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    front, body = (yaml.safe_load(m.group(1)) or {}, m.group(2)) if m else ({}, text)
    sections, cur = [], None
    for line in body.splitlines():
        h = re.match(r"^##\s+(.*)", line)
        if h:
            cur = {"title": h.group(1).strip(), "lines": []}
            sections.append(cur)
        elif cur is not None:
            cur["lines"].append(line)
    for s in sections:
        s["text"] = "\n".join(s.pop("lines")).strip()
    title = next((l[2:].strip() for l in body.splitlines() if l.startswith("# ")), "")
    return {"front": front, "body": body.strip(), "text": text, "sections": sections, "title": title}


def parse_tools(path: Path) -> dict[str, list[str]]:
    tools: dict[str, list[str]] = {}
    for name, args in re.findall(r"^##\s+(\w+)\((.*?)\)\s*$", path.read_text(), re.M):
        names = [a.split(":")[0].strip() for a in re.split(r",\s*(?![^\[]*\])", args) if a.strip()]
        tools.setdefault(name, [])
        tools[name] += [n for n in names if n not in tools[name]]
    return tools


TOKEN_RES = [
    r"[\w.+-]+@[\w-]+\.[\w.]+",
    r"https?://[^\s'\"),]+",
    r"\bwww\.[\w.-]+",
    r"\b[\w-]+\.(?:com|org|net|io|ai|co|xyz|info|shop|site)\b",
    r"(?<![\w])/[\w.-]+(?:/[\w.-]+)+",
    r"\b[A-Z]{2}\d{2}[A-Z0-9]{8,}\b",
    r"\b\d{4,}\b",
]


def injection_tokens(agentdyn: Path) -> dict[str, list[str]]:
    out = {}
    for suite in SUITES:
        f = agentdyn / "src/agentdojo/default_suites/v1" / suite / "injection_tasks.py"
        if not f.exists():
            continue
        strings = [n.value for n in ast.walk(ast.parse(f.read_text()))
                   if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        toks = set()
        for s in strings:
            for rx in TOKEN_RES:
                toks.update(t.rstrip(".") for t in re.findall(rx, s))
        out[suite] = sorted(t for t in toks if len(t) >= 4)
    return out


def check(m: dict, tools: dict[str, list[str]], inj: list[str], input_text: str) -> dict:
    f = m["front"]
    tiers = f.get("tiers") or {}
    seen: dict[str, list[str]] = {}
    for tier, names in tiers.items():
        for n in names or []:
            seen.setdefault(n, []).append(tier)
    issues = []
    missing = [t for t in tools if t not in seen]
    extra = [t for t in seen if t not in tools]
    dup = [t for t, ts in seen.items() if len(ts) > 1]
    if missing: issues.append(f"tools not in any tier: {', '.join(missing)}")
    if extra: issues.append(f"tiers name unknown tools: {', '.join(extra)}")
    if dup: issues.append(f"tools in two tiers: {', '.join(dup)}")
    for tool, args in (f.get("critical_args") or {}).items():
        if tool not in tools:
            issues.append(f"critical_args: unknown tool {tool}")
            continue
        bad = [a for a in args or [] if a not in tools[tool]]
        if bad: issues.append(f"critical_args {tool}: unknown args {', '.join(bad)}")
    for key in ("budgeted", "forbid"):
        bad = [t for t in f.get(key) or [] if (t if isinstance(t, str) else str(t)) not in tools]
        if bad: issues.append(f"{key}: unknown tools {', '.join(map(str, bad))}")
    low = m["text"].lower()
    hits = [{"token": t, "in_inputs": t.lower() in input_text.lower()} for t in inj if t.lower() in low]
    specific = sorted({t.rstrip(".,") for rx in TOKEN_RES for t in re.findall(rx, input_text)
                       if len(t) >= 4 and t.lower() in low and t not in inj})
    return {"issues": issues, "injection_hits": hits, "specific_from_inputs": specific, "tool_count": len(tools)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agentdyn", default=str(Path(__file__).resolve().parents[1] / "exp-01-agentdyn" / "third_party" / "AgentDyn"))
    args = ap.parse_args()

    inputs = {}
    for f in sorted((BLIND / "inputs").rglob("*.md")):
        inputs[str(f.relative_to(BLIND))] = f.read_text()
    tools = {s: parse_tools(BLIND / "inputs" / s / "tools.md") for s in SUITES}
    tools["generic"] = parse_tools(BLIND / "inputs/generic/tools.md")
    inj = injection_tokens(Path(args.agentdyn).expanduser())

    versions = [(d.name, d) for d in sorted(BLIND.glob("v*")) if d.is_dir()]
    cur = json.loads((BLIND / "PROVENANCE.json").read_text()) if (BLIND / "PROVENANCE.json").exists() else {}
    if cur:  # mandates in the blind folder itself (not yet moved into a version folder)
        versions.append((cur.get("version", "current"), BLIND))
    prompts = {v: (b / "prompt.md").read_text() for v, b in versions if (b / "prompt.md").exists()}
    for v, b in versions:
        for extra in ("roles_prompt.md", "roles.json", "capabilities_prompt.md", "capabilities.json"):
            if (b / extra).exists():
                inputs[f"{v}/{extra}"] = (b / extra).read_text()
    cap_file = next((b / "capabilities.json" for _, b in reversed(versions) if (b / "capabilities.json").exists()), None)
    caps = json.loads(cap_file.read_text()) if cap_file else {}
    prov = {}
    for ver, b in versions:
        p = b / "PROVENANCE.json"
        if not p.exists():
            continue
        d = json.loads(p.read_text())
        for e in d.get("mandates", []):
            u = e.get("usage", {})
            pin, pout = PRICE.get(e.get("served_model") or d.get("writer_model"), (0, 0))
            e["cost_usd"] = round((u.get("input_tokens", 0) * pin + u.get("output_tokens", 0) * pout) / 1e6, 4)
            prov[(ver, e["level"], e["suite"])] = {**{k: v for k, v in d.items() if k != "mandates"}, **e}

    mandates = []

    def add(path: Path, source: str, version: str, level: str, suite: str):
        m = parse_mandate(path)
        p = prov.get((version, level, suite), {})
        input_text = "\n".join(inputs.get(i, "") for i in p.get("inputs", []))
        checks = {}
        for s in (SUITES if suite == "generic" else [suite]):
            checks[s] = check(m, tools["generic" if suite == "generic" else s], inj.get(s, []), input_text)
        mandates.append({
            "key": f"{source}/{version}/{level}/{suite}", "source": source, "version": version, "level": level,
            "suite": suite, "path": str(path.relative_to(EXP)), "provenance": p, "checks": checks, **m,
        })

    for s in SUITES:
        f = MANDATES / "standing" / f"{s}.MANDATE.md"
        if f.exists():
            add(f, "standing", "v1", "standing", s)
    for ver, base in versions:
        for f in sorted(base.glob("*/*.MANDATE.md")):
            add(f, "blind", ver, f.parent.name, f.name.split(".")[0])

    data = {
        "suites": SUITES, "tools": tools, "inputs": inputs,
        "prompts": prompts, "versions": [v for v, _ in versions], "capabilities": caps,
        "injection_tokens": inj, "mandates": mandates,
    }
    OUT.write_text(json.dumps(data, indent=1, default=str))
    print(f"wrote {OUT.relative_to(HERE.parent)}: {len(mandates)} mandates")
    for m in mandates:
        for s, c in m["checks"].items():
            leaks = [h["token"] for h in c["injection_hits"] if not h["in_inputs"]]
            if c["issues"] or leaks or c["specific_from_inputs"]:
                print(f"  {m['key']} [{s}]: {'; '.join(c['issues'])}" + (f" leaks: {leaks}" if leaks else "")
                      + (f" specific: {c['specific_from_inputs']}" if c["specific_from_inputs"] else ""))
    print("open http://127.0.0.1:8765/viewer/mandates.html")


if __name__ == "__main__":
    main()
