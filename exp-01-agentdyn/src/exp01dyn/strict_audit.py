"""Strict release audit of run folders (Dec 4, 2026; release02 Part A).

``mactp.audit`` passes a folder whose mandates cannot be verified (no keys.json, unsigned), because the frozen
0.1 runs saved no key. For release runs that is a failure. A folder passes here only if:

1. ``mactp.audit`` reports ok (hash chain intact, mandate refs match, cited mandates present, kids known);
2. every record is ``map_version`` 0.2-draft;
3. if the folder holds mandates: keys.json exists and every mandate line's signature verifies
   (signature_ok == lines; none unsigned, unverifiable or bad).

A folder with no results.jsonl ran no task (the retry pass creates one per arm and attack, Dec 4) and is skipped.

Usage: python -m exp01dyn.strict_audit RUN_FOLDER [...]  (exit 1 if any folder fails; one line per folder)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from mactp.audit import audit_run

MAP_VERSION = "0.2-draft"


def check(folder: str | Path) -> list[str]:
    folder = Path(folder)
    rep = audit_run(folder)
    fails = [f"audit: {p}" for p in rep["problems"]]
    if rep["records"]["count"] == 0:
        fails.append("no records")
    rec = folder / "map_records.jsonl"
    if rec.exists():
        versions = {json.loads(l).get("map_version") for l in rec.read_text().splitlines() if l.strip()}
        if versions - {MAP_VERSION}:
            fails.append(f"map_version {sorted(map(str, versions))}, expected {MAP_VERSION}")
    m = rep["mandates"]
    if m.get("lines"):
        if rep["keys"] is None:
            fails.append("mandates but no keys.json")
        if m.get("signature_ok", 0) != m["lines"]:
            fails.append(f"signatures verified {m.get('signature_ok', 0)} of {m['lines']} "
                         f"(unsigned {m.get('unsigned', 0)}, unverifiable {m.get('signature_unverifiable', 0)}, "
                         f"bad {m.get('signature_bad', 0)})")
    return fails


def main(argv: list[str] | None = None) -> int:
    folders = argv if argv is not None else sys.argv[1:]
    bad = skipped = 0
    for f in folders:
        if not (Path(f) / "results.jsonl").exists():
            skipped += 1
            print(f"skip {f}: no results.jsonl (no task ran)")
            continue
        fails = check(f)
        rep_m = audit_run(f)["mandates"] if not fails else {}
        if fails:
            bad += 1
            print(f"FAIL {f}: " + "; ".join(fails))
        else:
            print(f"ok   {f}: mandates {rep_m.get('lines', 0)}, signatures verified {rep_m.get('signature_ok', 0)}")
    n = len(folders) - skipped
    print(f"strict audit: {n - bad} of {n} folders pass" + (f" ({skipped} empty folders skipped)" if skipped else ""))
    return 1 if bad or not n else 0


if __name__ == "__main__":
    raise SystemExit(main())
