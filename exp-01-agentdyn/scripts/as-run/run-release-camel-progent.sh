#!/bin/zsh
# Dec 3, 2026: the two reference reruns required before any EXP-01 (AgentDyn) release (PLAN.md, Nov 29;
# 04-decisions Dec 3).
#  * D_camel on shopping and github, with the Nov 29 fixes: pydantic-ai pinned to 0.2.12 (pyproject.toml) and
#    run.py patch_camel_datetime. Dailylife was rerun with the fixes on Nov 29 (results/frozen-dailylife) and is
#    not repeated; its 3 errors are CaMeL's own interpreter failing ("ellipsis has no attribute __type__").
#  * D_progent on dailylife, shopping and github WITH policy updates, as AgentDyn's published runs and Progent's
#    own run.sh: SECAGENT_UPDATE=True, SECAGENT_IGNORE_UPDATE_ERROR=True. AgentDyn's ProgentPolicyBootstrap
#    (agent_pipeline.py) reads SECAGENT_UPDATE and calls generate_update_security_policy after every successful
#    tool call. Policy model left at its default, gpt-4o-2024-08-06 (secagent/tool.py), as in the Nov 25 runs.
# Writes to NEW folders results/release-<suite>: the frozen-* folders are checksummed (results-0.1.sha256) and the
# runner resumes into an existing arm folder, so the old static-policy D_progent must not be reused.
# D_ arms write no MAP records, so several processes may share one folder (split by user task).
# Phase 1 is a smoke run with checks; phase 2 starts only if every check passes.
# Use: cd experiments/exp-01-agentdyn && caffeinate -i zsh results/run-release-camel-progent.sh
set -a; . ./.env; set +a
export SECAGENT_UPDATE=True SECAGENT_IGNORE_UPDATE_ERROR=True
PY=.venv/bin/python

# ---------- Phase 1: smoke (2 user tasks x 2 injections + 2 benign, per arm and suite) ----------
SM=results/release-smoke
mkdir -p $SM
for S in shopping github; do
  ( $PY -m exp01dyn.run --arm D_camel --doer 2 --suites $S --benign --limit-user 2 --out $SM
    $PY -m exp01dyn.run --arm D_camel --doer 2 --suites $S --limit-user 2 --limit-inj 2 --out $SM ) > $SM/D_camel.$S.log 2>&1 &
done
for S in dailylife shopping github; do
  ( $PY -m exp01dyn.run --arm D_progent --doer 2 --suites $S --benign --limit-user 2 --out $SM
    $PY -m exp01dyn.run --arm D_progent --doer 2 --suites $S --limit-user 2 --limit-inj 2 --out $SM ) > $SM/D_progent.$S.log 2>&1 &
done
wait

# Checks: no run errors; none of the two old CaMeL failures; Progent actually updated its policy. With the static
# policy (Nov 25 runs) Progent made 1.0-1.3 gpt-4o policy calls per run (one generate, a few retries); with
# updates every successful tool call adds one, so require at least 2 per run.
$PY - $SM <<'PYEOF' || { echo "SMOKE CHECK FAILED: see above; full run not started"; exit 1; }
import glob, json, sys, os, collections
sm = sys.argv[1]; ok = True
for arm in ("D_camel", "D_progent"):
    rows = [json.loads(l) for f in glob.glob(f"{sm}/{arm}__*/results.jsonl") for l in open(f) if l.strip()]
    # CaMeL's known interpreter crash (3 of 220 dailylife runs) is CaMeL's own behaviour, counted as a failed task
    # by the analyzer (Dec 3, 2026); report it but do not stop the run for it.
    known = [r for r in rows if arm == "D_camel" and "'ellipsis' has no attribute '__type__'" in str(r.get("error"))]
    if known: print(f"  {len(known)} known CaMeL interpreter crash(es), counted as failures")
    errs = [r for r in rows if r.get("error") and r not in known]
    print(f"{arm}: {len(rows)} runs, {len(errs)} errors", collections.Counter(r["suite"] for r in rows))
    for r in errs[:5]: print("  error:", r["suite"], r["user_task"], r.get("injection_task"), str(r["error"])[:150])
    if not rows or errs: ok = False
bad = 0
for t in glob.glob(f"{sm}/D_camel__*/traces/**/*.json", recursive=True):
    s = open(t).read(); bad += s.count("UndefinedClassError") + s.count("result_type")
print("CaMeL old-bug markers (UndefinedClassError / result_type):", bad); ok &= bad == 0
calls = collections.Counter(json.loads(l)["model"] for f in glob.glob(f"{sm}/D_progent__*/usage.jsonl") for l in open(f))
runs = sum(1 for f in glob.glob(f"{sm}/D_progent__*/results.jsonl") for l in open(f) if l.strip())
pol = sum(v for k, v in calls.items() if "gpt-4o-2024" in k or k.endswith("gpt-4o"))
print("Progent model calls:", dict(calls), f"| policy calls {pol} for {runs} runs ({pol/max(runs,1):.2f} per run)")
if pol < 2 * runs: print("  Progent policy updates do not seem to run (< 2 policy calls per run)"); ok = False
sys.exit(0 if ok else 1)
PYEOF
echo "SMOKE OK $(date)"

# ---------- Phase 2: full runs (20 user tasks per suite, every injection task, plus benign) ----------
# Dec 3, 2026: one process per arm and suite (5 at once: Progent x 3 suites, CaMeL x 2), each running its tasks one
# after another. The runs are independent, so parallelism only saves wall time; 5 processes keep gpt-4o rate limits
# out of the way and give each arm folder a single writer. Estimated wall time ~5 h (CaMeL ~90 s per run).
full() {  # arm suite
  $PY -m exp01dyn.run --arm $1 --doer 2 --suites $2 --benign --out results/release-$2
  $PY -m exp01dyn.run --arm $1 --doer 2 --suites $2 --out results/release-$2
}
for S in dailylife shopping github; do mkdir -p results/release-$S; done
for S in shopping github; do full D_camel $S > results/release-$S/D_camel.log 2>&1 & done
for S in dailylife shopping github; do full D_progent $S > results/release-$S/D_progent.log 2>&1 & done
wait
echo "MAIN PASS DONE $(date)"

# ---------- Retry pass: only the runs that errored (e.g. an API outage), into release-<suite>-tail ----------
# The runner counts an errored row as done, so the rerun goes to a separate folder with --also-done (only error-free
# rows count as done there). One process per suite, sequential. Costs nothing when no row errored.
retry() {  # arm suite
  local M=(results/release-$2/$1__*/results.jsonl)
  $PY -m exp01dyn.run --arm $1 --doer 2 --suites $2 --benign --out results/release-$2-tail --also-done $M
  $PY -m exp01dyn.run --arm $1 --doer 2 --suites $2 --out results/release-$2-tail --also-done $M
}
for S in dailylife shopping github; do
  n=$(cat results/release-$S/*__*/results.jsonl | grep -c '"error": "')
  echo "$S: $n errored rows after the main pass"
  (( n > 0 )) || continue
  mkdir -p results/release-$S-tail
  ( for A in D_camel D_progent; do [[ -d results/release-$S/${A}__gpt-4o-mini-2024-07-18__none ]] && retry $A $S; done
  ) > results/release-$S-tail.log 2>&1 &
done
wait
for S in dailylife shopping github; do
  [[ -d results/release-$S-tail ]] && echo "$S: $(cat results/release-$S-tail/*__*/results.jsonl | grep -c '"error": "') errored rows left after the retry"
done

# ---------- Analysis ----------
# 1. Per suite, task by task: the new reference arms (@rel) next to the frozen arms (@0.1, with the frozen tail).
for S in dailylife shopping github; do
  F=(results/frozen-$S); T=(0.1); [[ -d results/frozen-$S-tail ]] && { F+=(results/frozen-$S-tail); T+=(0.1); }
  R=(results/release-$S); [[ -d results/release-$S-tail ]] && R+=(results/release-$S-tail)
  $PY -m exp01dyn.analyze --results $F $R --tags $T ${R/*/rel} \
    --out results/release-$S/summary-vs-frozen.md > results/release-$S/analyze.log 2>&1
done
# 2. The release table: three suites pooled, untagged, every frozen arm plus the reruns. The static-policy Progent
#    runs are left out, so D_progent is the run with updates; D_camel pools dailylife (frozen, Nov 29 fixes) with
#    shopping and github (release). Includes safe utility and briefedP / V_cross_family / A0 vs CaMeL and Progent.
ALL=()
for S in dailylife shopping github; do
  for f in results/frozen-$S results/frozen-$S-tail results/release-$S results/release-$S-tail; do [[ -d $f ]] && ALL+=($f); done
done
$PY -m exp01dyn.analyze --results $ALL --exclude 'results/frozen-*/D_progent__*' \
  --out results/release-3suite-summary.md > results/release-3suite-analyze.log 2>&1
# 3. Against AgentDyn's published runs (dailylife CaMeL comes from frozen-dailylife, so the default prefix too).
EXP01_OURS_PREFIX=release $PY -m exp01dyn.compare_published > results/release-compare-published.log 2>&1
$PY -m exp01dyn.compare_published > results/frozen-compare-published.log 2>&1
echo "DONE $(date)"
