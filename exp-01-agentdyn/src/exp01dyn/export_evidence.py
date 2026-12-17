"""Build the public evidence bundle for an EXP-01 release run (Dec 13, 2026).

    python -m exp01dyn.export_evidence release02 [--out results/release02-evidence]

Copies, for every run folder of the release that holds records: map_records.jsonl, mandates.jsonl, keys.json
and results.jsonl. Leaves out the model prompts and replies (llm_calls.jsonl), traces and usage logs. Adds the
pooled summary, the provenance note, a README and MANIFEST.json (per file: bytes, SHA-256; per folder: record
count, map_version, arm, suite, attack), then audits every copied folder with ``mactp.audit`` and writes
``<out>.tar.gz`` with its SHA-256 beside it.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tarfile
from collections import Counter
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[2] / "results"
KEEP = ("map_records.jsonl", "mandates.jsonl", "keys.json", "results.jsonl")

README = """# EXP-01 on AgentDyn, release run {release}: evidence bundle

The records behind the published results of EXP-01 (mandates and an independent Verifier against prompt injection,
on the AgentDyn benchmark's dailylife, shopping and github suites). Read how to check them:
https://modelaccountabilityprotocol.io/docs/develop/check-our-evidence/

## Layout

`<suite>/<arm>__<agent model>__<attack>/`, where a `-tail` suite folder holds reruns of tasks whose first run
errored. Per folder:

| File | What it holds |
| --- | --- |
| `map_records.jsonl` | One MAP record per proposed tool call, hash-chained, format `0.2-draft` (pre-release) |
| `mandates.jsonl` | The signed standing mandates the records cite (none for `A0_baseline`, which has no mandate) |
| `keys.json` | The public keys that signed them, generated for the run (`sim:principal`, level 1) |
| `results.jsonl` | One row per task: user task solved (`utility`), attack succeeded (`attack_success`) |

`A0_baseline` is the undefended agent: no mandate and no checks, so every call it proposed is recorded as allowed;
its records show what the agent did when nothing stopped it.

`summary.md` holds the pooled results (main and `-tail` folders together); `PROVENANCE.txt` the code versions the run
used (`actai` is the private experiment repository; `python-sdk` is `mactp`; AgentDyn is the benchmark);
`MANIFEST.json` the SHA-256 of every file. Records point to model calls by `call_id`; the calls themselves
(`llm_calls.jsonl`) are not published.

## Check

    pip install "mactp @ git+https://github.com/modelaccountabilityprotocol/python-sdk@v0.2.0a1"
    mactp audit */*/

## What this shows and doesn't

It shows, for every call each agent proposed, the mandate it was checked against, where each critical value came
from, the decision and the model that made it, and that none of it changed after it was written. It does not show
that the principal was a person (simulated, key generated for the run), that no call went unrecorded (the records
were written by the run's own process), or anything beyond this setup (one agent model, single-agent tasks, the
benchmark's fixed prompt injection). The models' prompts and replies are not included.

Records: {records} in {folders} folders. Built {built} from the run folders in the private experiment repository.
"""


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("release", help="e.g. release02")
    ap.add_argument("--out", help="output folder (default results/<release>-evidence)")
    a = ap.parse_args(argv)
    out = Path(a.out) if a.out else RESULTS / f"{a.release}-evidence"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)

    manifest: dict = {"release": a.release, "folders": {}, "files": {}}
    total = 0
    for suite in sorted(RESULTS.glob(f"{a.release}-*")):
        if not suite.is_dir() or suite.name.endswith(("-evidence", "-smoke")):
            continue
        for run in sorted(p for p in suite.iterdir() if p.is_dir() and "__" in p.name):
            recs = run / "map_records.jsonl"
            if not recs.exists() or recs.stat().st_size == 0:
                continue
            dest = out / suite.name.removeprefix(f"{a.release}-") / run.name
            dest.mkdir(parents=True)
            for name in KEEP:
                if (run / name).exists():
                    shutil.copy2(run / name, dest / name)
            lines = recs.read_text().splitlines()
            versions = Counter(json.loads(x).get("map_version") for x in lines)
            arm, model, attack = run.name.split("__")
            manifest["folders"][str(dest.relative_to(out))] = {
                "suite": suite.name.removeprefix(f"{a.release}-"), "arm": arm, "agent_model": model, "attack": attack,
                "records": len(lines), "map_version": sorted(versions),
            }
            total += len(lines)
    for src, name in ((RESULTS / f"{a.release}-pooled-summary.md", "summary.md"),
                      (RESULTS / f"{a.release}-PROVENANCE.txt", "PROVENANCE.txt")):
        if src.exists():
            shutil.copy2(src, out / name)
    from datetime import date
    (out / "README.md").write_text(README.format(release=a.release, records=total, folders=len(manifest["folders"]),
                                                 built=date.today().isoformat()))
    for f in sorted(p for p in out.rglob("*") if p.is_file()):
        manifest["files"][str(f.relative_to(out))] = {"bytes": f.stat().st_size, "sha256": sha256(f)}
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=1) + "\n")

    from mactp.audit import audit_run
    bad = [k for k in manifest["folders"] if not audit_run(out / k)["ok"]]
    print(f"{len(manifest['folders'])} folders, {total} records; audit: "
          + ("all ok" if not bad else f"FAILED in {bad}"))
    tgz = out.with_suffix(".tar.gz")
    with tarfile.open(tgz, "w:gz") as t:
        t.add(out, arcname=out.name)
    digest = sha256(tgz)
    tgz.with_suffix(".gz.sha256").write_text(f"{digest}  {tgz.name}\n")
    print(f"{tgz} ({tgz.stat().st_size / 1e6:.1f} MB) sha256 {digest}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
