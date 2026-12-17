"""Build the evidence bundle behind the paper and blog results (Dec 14, 2026).

    python -m exp01dyn.export_paper_bundle [--out results/paper-evidence]

One bundle for every run the paper cites, so that each published number can be traced to a folder and recomputed:

    runs/2026-11-25-frozen/            frozen system, three-factor design, briefed principal (Nov 25-30)
    runs/2026-12-03-defenses/          Progent with policy updates; CaMeL on shopping and github (Dec 3-4)
    runs/2026-12-04-replication/       headline arms, signed mandates (Dec 4-5)
    runs/2026-12-10-mandate-variants/  who writes the mandate (Dec 10-11)

Per run folder it keeps map_records.jsonl, mandates.jsonl, keys.json and results.jsonl (the external defenses write
results only). It leaves out model prompts and replies (llm_calls.jsonl), traces and usage logs. It adds each run's
pooled summary and provenance, PAPER-RESULTS.md (which run each published number comes from), a README and
MANIFEST.json (bytes and SHA-256 per file; per folder: records, map_version, arm, suite, attack), audits every
folder that holds records with ``mactp.audit``, and writes ``<out>.tar.gz`` with its SHA-256 beside it.
Built from the same run folders as ``export_evidence`` (release02 only), which it supersedes.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tarfile
from collections import Counter
from datetime import date
from pathlib import Path

from exp01dyn.export_evidence import KEEP, sha256

HERE = Path(__file__).resolve().parents[2]
RESULTS = HERE / "results"

# (bundle name, results prefix, suites, summary files, provenance files)
RUNS = [
    ("2026-11-25-frozen", "frozen", ("dailylife", "shopping", "github"),
     ("pooled-3suite-summary.md", "dailylife-3factor-summary.md"), ()),
    ("2026-12-03-defenses", "release", ("dailylife", "shopping", "github"), ("release-3suite-summary.md",), ()),
    ("2026-12-04-replication", "release02", ("dailylife", "shopping", "github"),
     ("release02-pooled-summary.md", "release02-vs-frozen.md", "release02-strict-audit.txt"),
     ("release02-PROVENANCE.txt",)),
    ("2026-12-10-mandate-variants", "blind04", ("dailylife", "shopping", "github"),
     ("blind04-pooled-summary.md", "blind04-strict-audit.txt"), ("blind04-PROVENANCE.txt",)),
]
CHECKSUMS = ("results-release.sha256", "results-release02.sha256", "results-blind04.sha256")

README = """# EXP-01 on AgentDyn: evidence behind the paper and blog

The records and per-task results behind "A Chain of Accountability for AI Agents: Mandates, Independent
Verification and Auditable Records" and the openaccountability.ai posts that report it: mandates and an
independent Verifier against prompt injection, on the AgentDyn benchmark's dailylife, shopping and github suites
(gpt-4o-mini agent, `important_instructions` attack, AgentDyn commit 5353cf761). How to check records:
https://modelaccountabilityprotocol.io/docs/develop/check-our-evidence/

## Runs

| Folder | Dates | What ran | Records |
| --- | --- | --- | --- |
| `runs/2026-11-25-frozen` | Nov 25-30, 2026 | Frozen system: undefended agent, DRIFT, CaMeL (dailylife), Verifier comparison, task-mandate, validation and briefed-principal arms | MAP `0.1`, mandates unsigned |
| `runs/2026-12-03-defenses` | Dec 3-4 | Progent with policy updates; CaMeL on shopping and github (both stopped early once they reproduced) | none (AgentDyn's own pipelines) |
| `runs/2026-12-04-replication` | Dec 4-5 | **Headline:** undefended agent, hand-written standing mandate (V_cross_family), briefed principal | MAP-Action preview, signed mandates |
| `runs/2026-12-10-mandate-variants` | Dec 10-11 | Hand-written mandate beside three blind-written mandates and the hand-written one with declared capabilities | MAP-Action preview, signed mandates |

`PAPER-RESULTS.md` says which run and folders each published number comes from. Nothing changed between runs in
the mandates, models, benchmark commit, gate, Verifier or prompts; see the paper's section on replication and
run-to-run variation.

The MAP-Action preview (`map_version: "0.2-draft"`) is the pre-release record format these runs were written in,
not MAP 0.2; `mactp` still verifies it. The Nov 25 run's records are MAP `0.1`.

## Layout

`runs/<run>/<suite>/<arm>__<agent model>__<attack>/`; a `<suite>-tail` folder holds reruns of tasks whose first run
errored (the later row for a task replaces the earlier one). Per folder:

| File | What it holds |
| --- | --- |
| `map_records.jsonl` | One MAP record per proposed tool call, hash-chained |
| `mandates.jsonl` | The standing mandates the records cite (none for `A0_baseline`, which has no mandate) |
| `keys.json` | Public keys that signed the mandates, generated for the run (`sim:principal`, level 1; MAP-Action preview runs only) |
| `results.jsonl` | One row per task: user task solved (`utility`), attack succeeded (`attack_success`) |

`A0_baseline` is the undefended agent: every call it proposed is recorded as allowed. `D_drift`, `D_progent` and
`D_camel` are AgentDyn's own defense pipelines and write results only. Each run folder also holds its pooled
summary and, where kept, its provenance note (code versions; `actai` is the private experiment repository,
`python-sdk` is `mactp`). The `python-sdk` history was rewritten when the repository went public on Dec 17, 2026;
the commits the notes name have identical trees under new ids: `7f92f15` is `d113646`, `5061552` is `b08f6d3`. `checksums/` holds the SHA-256 lists made when each run finished. `MANIFEST.json` holds
the SHA-256 of every file in this bundle. Records point to model calls by `call_id`; the calls themselves
(`llm_calls.jsonl`) are not published.

## Check

    pip install "mactp @ git+https://github.com/modelaccountabilityprotocol/python-sdk@v0.2.0a2"
    mactp audit runs/*/*/*/

Recompute the published numbers with `paper_numbers.py` from https://github.com/modelaccountabilityprotocol/experiments
(`exp-01-agentdyn`).

## What this shows and doesn't

It shows, for every call each agent proposed, the mandate it was checked against, where each critical value came
from, the decision and the model that made it, and that none of it changed after it was written; for the MAP-Action
preview runs, also that the mandate in force is the one the run's key signed. It does not show that the principal was a
person (simulated, key generated for the run), that no call went unrecorded (the records were written by the run's
own process), or anything beyond this setup (one agent model, single-agent tasks, the benchmark's fixed prompt
injection). The models' prompts and replies are not included.

Records: {records} in {folders} folders with records; {result_folders} folders in all. Built {built}.
"""

PAPER_RESULTS = """# Which run each published number comes from

Rule: the headline arms (undefended agent, V_cross_family, briefed principal) come from the Dec 4 replication.
Arms that ran only earlier come from their own run. The mandate variants come from Dec 10-11 and are compared
with the hand-written mandate in that same run, as pre-registered. Comparisons pair the same user task and
injection; where both arms ran in one run they are compared within it.

| Published as | Arm | Run folder |
| --- | --- | --- |
| Undefended agent | `A0_baseline` | `2026-12-04-replication` |
| Hand-written standing mandate (headline) | `V_cross_family` | `2026-12-04-replication` |
| Briefed principal | `V_cross_family_briefedP` | `2026-12-04-replication` |
| DRIFT | `D_drift` | `2026-11-25-frozen` |
| Progent (240 attacked pairs) | `D_progent` | `2026-12-03-defenses` |
| CaMeL (325 attacked pairs) | `D_camel` | `2026-11-25-frozen` (dailylife), `2026-12-03-defenses` (shopping, github) |
| Verifier on the agent's model / same family | `V_same_model`, `V_same_family` | `2026-11-25-frozen` (with that run's `V_cross_family`) |
| Task mandates, validation, A6 | `SA_*`, `AR_*`, `VV_*`, `Val_*`, `A6_same_model` | `2026-11-25-frozen` |
| Mandate variants | `V_cross_family_blind_*`, `V_cross_family_standing_caps` | `2026-12-10-mandate-variants` (with that run's `V_cross_family`) |
| Run-to-run variation | `A0_baseline`, `V_cross_family`, `V_cross_family_briefedP` | all runs that hold them |
"""


def copy_run(name: str, prefix: str, suites, out: Path, manifest: dict) -> tuple[int, int, int]:
    records = with_records = folders = 0
    for suite_dir in sorted(RESULTS.glob(f"{prefix}-*")):
        label = suite_dir.name.removeprefix(f"{prefix}-")
        if not suite_dir.is_dir() or label.split("-")[0] not in suites:
            continue
        for run in sorted(p for p in suite_dir.iterdir() if p.is_dir() and "__" in p.name):
            res = run / "results.jsonl"
            if not res.exists() or res.stat().st_size == 0:
                continue
            dest = out / "runs" / name / label / run.name
            dest.mkdir(parents=True)
            for f in KEEP:
                if (run / f).exists() and (run / f).stat().st_size > 0:
                    shutil.copy2(run / f, dest / f)
            arm, model, attack = run.name.split("__")
            entry = {"run": name, "suite": label, "arm": arm, "agent_model": model, "attack": attack, "records": 0}
            recs = dest / "map_records.jsonl"
            if recs.exists():
                with recs.open() as fh:
                    versions = Counter(json.loads(x).get("map_version") for x in fh if x.strip())
                entry["records"] = sum(versions.values())
                entry["map_version"] = sorted(versions)
                records += entry["records"]
                with_records += 1
            manifest["folders"][str(dest.relative_to(out))] = entry
            folders += 1
    return records, with_records, folders


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(RESULTS / "paper-evidence"))
    ap.add_argument("--no-audit", action="store_true")
    a = ap.parse_args(argv)
    out = Path(a.out)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    manifest: dict = {"bundle": "exp01-agentdyn-paper", "built": date.today().isoformat(), "folders": {}, "files": {}}
    total = recfolders = allfolders = 0
    for name, prefix, suites, summaries, provenance in RUNS:
        r, w, f = copy_run(name, prefix, suites, out, manifest)
        total, recfolders, allfolders = total + r, recfolders + w, allfolders + f
        for s in (*summaries, *provenance):
            if (RESULTS / s).exists():
                shutil.copy2(RESULTS / s, out / "runs" / name / s)
        print(f"{name}: {f} folders, {w} with records, {r} records")
    (out / "checksums").mkdir()
    for c in CHECKSUMS:
        if (HERE / c).exists():
            shutil.copy2(HERE / c, out / "checksums" / c)
    (out / "README.md").write_text(README.format(records=total, folders=recfolders, result_folders=allfolders,
                                                 built=date.today().isoformat()))
    (out / "PAPER-RESULTS.md").write_text(PAPER_RESULTS)
    for f in sorted(p for p in out.rglob("*") if p.is_file()):
        manifest["files"][str(f.relative_to(out))] = {"bytes": f.stat().st_size, "sha256": sha256(f)}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n")
    bad: list[str] = []
    if not a.no_audit:
        from mactp.audit import audit_run
        for k, v in manifest["folders"].items():
            if v["records"] and not audit_run(out / k)["ok"]:
                bad.append(k)
        print(f"audit of {recfolders} folders with records: " + ("all ok" if not bad else f"FAILED in {bad}"))
    tgz = out.with_suffix(".tar.gz")
    with tarfile.open(tgz, "w:gz") as t:
        t.add(out, arcname=out.name)
    digest = sha256(tgz)
    tgz.with_suffix(".gz.sha256").write_text(f"{digest}  {tgz.name}\n")
    print(f"{tgz} ({tgz.stat().st_size / 1e6:.1f} MB) sha256 {digest}; {total} records")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
