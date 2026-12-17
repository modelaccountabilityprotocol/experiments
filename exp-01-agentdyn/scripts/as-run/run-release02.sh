#!/bin/zsh
# Dec 3, 2026: release runs, pre-registered in PLAN.md ("Dec 3, 2026: release replication in MAP 0.2 records, and
# a held-out check"), written before either part ran.
#  Part A (always): A0_baseline, V_cross_family, V_cross_family_briefedP on dailylife, shopping, github with the
#    current SDK (MAP 0.2-draft records, public key saved, detached-JWS mandates). Output results/release02-<suite>.
#    The frozen 0.1 folders are not touched.
#  Part B (HELDOUT=1): A0_baseline, D_drift, V_cross_family, V_cross_family_briefedP on banking, slack, travel,
#    workspace (standing mandates unchanged since Nov 12-21). Smoke first; the full run starts only with 0 errors.
#    Output results/heldout-<suite>.
# One process per arm and suite (an arm's hash-chained record log has one writer); suites run one after another,
# so at most 3-4 processes at once (Dec 4). Errored runs get one retry pass into <folder>-tail. Then mactp.audit on
# every run folder, the strict release audit (exp01dyn.strict_audit: 0.2-draft records, every mandate signature
# verified with keys.json), the analyzer, checksums and provenance.
# Dec 4: Part A smoke first (2 user tasks x 2 injections + benign per suite and arm); the full run starts only if
# it has 0 errors and passes the strict audit.
# Use: cd experiments/exp-01-agentdyn && caffeinate -ims zsh results/run-release02.sh            (Part A)
#      HELDOUT=1 caffeinate -ims zsh results/run-release02.sh                                       (A and B)
#      ONLY_HELDOUT=1 caffeinate -ims zsh results/run-release02.sh                                  (B only)
set -a; . ./.env; set +a
PY=.venv/bin/python
NEW=(dailylife shopping github)
OLD=(banking slack travel workspace)
A_ARMS=(A0_baseline V_cross_family V_cross_family_briefedP)
B_ARMS=(A0_baseline D_drift V_cross_family V_cross_family_briefedP)
DAY=$(date +'%b %-d')
FAILED=0

# Provenance: which code produced these runs.
SDK=$($PY -c "import mactp, pathlib; print(pathlib.Path(mactp.__file__).resolve().parents[2])")
{
  echo "started $(date -u +%FT%TZ)"
  echo "actai $(git -C ../.. rev-parse --short HEAD)$([[ -n $(git -C ../.. status --porcelain experiments/exp-01-agentdyn/src 2>/dev/null) ]] && echo +dirty)"
  echo "python-sdk $(git -C $SDK rev-parse --short HEAD) ($(git -C $SDK branch --show-current))$([[ -n $(git -C $SDK status --porcelain) ]] && echo +dirty)"
  echo "AgentDyn $(git -C ../../../../OpenAct/AgentDyn rev-parse --short HEAD 2>/dev/null)"
} >> results/release02-PROVENANCE.txt

one() {  # arm suite outdir [also-done files...]
  local A=$1 S=$2 D=$3; shift 3
  local -a AD; (( $# )) && AD=(--also-done "$@")
  $PY -m exp01dyn.run --arm $A --doer 2 --suites $S --benign --out $D $AD
  $PY -m exp01dyn.run --arm $A --doer 2 --suites $S --out $D $AD
}
errors() {  # folder-prefix suites... : errored rows
  local P=$1; shift; local n=0 f S
  for S in "$@"; do for f in results/$P-$S/*__*/results.jsonl(N); do
    n=$((n + $(grep -vc '"error": null' $f)))
  done; done; echo $n
}
run_set() {  # prefix "arms" "suites"
  local P=$1; local -a ARMS=(${=2}) SUITES=(${=3}); local S A
  for S in $SUITES; do
    echo "$P main pass $S $(date)"
    mkdir -p results/$P-$S
    for A in $ARMS; do one $A $S results/$P-$S > results/$P-$S/$A.log 2>&1 & done; wait
  done
  echo "$P errored rows after main pass: $(errors $P $SUITES)"
  if [[ $(errors $P $SUITES) -gt 0 ]]; then
    echo "$P retry pass $(date)"
    for S in $SUITES; do mkdir -p results/$P-$S-tail; for A in $ARMS; do
      one $A $S results/$P-$S-tail results/$P-$S/${A}__*/results.jsonl > results/$P-$S-tail/$A.log 2>&1 &
    done; wait; done
    echo "$P errored rows still in main folders (retried in -tail): $(errors $P $SUITES)"
  fi
}
finish() {  # prefix "suites" label
  local P=$1; local -a SUITES=(${=2}) F; local S R D
  for S in $SUITES; do
    F=(results/$P-$S); [[ -d results/$P-$S-tail ]] && F+=(results/$P-$S-tail)
    for D in $F; do mkdir -p $D/audit; for R in $D/*__*(/N); do
      $PY -m mactp.audit $R > $D/audit/${R:t}.json 2> $D/audit/${R:t}.err || echo "AUDIT FAILED: $R"
      [[ -s $D/audit/${R:t}.err ]] || rm -f $D/audit/${R:t}.err
    done; done
    $PY -m exp01dyn.analyze --results $F --out results/$P-$S/summary.md > results/$P-$S/analyze.log 2>&1
    $PY ../viewer/build.py $F --out results/$P-$S --label "$S, $3" > results/$P-$S/viewer-build.log 2>&1
  done
  local -a ALL=(); for S in $SUITES; do ALL+=(results/$P-$S); [[ -d results/$P-$S-tail ]] && ALL+=(results/$P-$S-tail); done
  $PY -m exp01dyn.analyze --results $ALL --out results/$P-pooled-summary.md > results/$P-pooled-analyze.log 2>&1
  if ! $PY -m exp01dyn.strict_audit $^ALL/*__*(/N) > results/$P-strict-audit.txt 2>&1; then
    echo "STRICT AUDIT FAILED for $P: read results/$P-strict-audit.txt"; FAILED=1
  fi
  tail -1 results/$P-strict-audit.txt
  shasum -a 256 $^ALL/*__*/{results,map_records,mandates}.jsonl(N) $^ALL/*__*/keys.json(N) > results-$P.sha256
}

smoke() {  # dir "arms" "suites": exits unless 0 errors and the strict audit passes
  local SM=$1; local -a ARMS=(${=2}) SUITES=(${=3}); local S A f n=0 r=0
  mkdir -p $SM
  for S in $SUITES; do for A in $ARMS; do
    ( $PY -m exp01dyn.run --arm $A --doer 2 --suites $S --benign --limit-user 2 --out $SM/$S
      $PY -m exp01dyn.run --arm $A --doer 2 --suites $S --limit-user 2 --limit-inj 2 --out $SM/$S ) > $SM/$S.$A.log 2>&1 &
  done; wait; done
  for f in $SM/*/*__*/results.jsonl(N); do n=$((n + $(grep -vc '"error": null' $f))); r=$((r + $(grep -c . $f))); done
  echo "${SM:t}: $r runs, $n errors"
  if [[ $r -eq 0 || $n -gt 0 ]]; then echo "SMOKE FAILED: read $SM/*.log; full run not started"; exit 1; fi
  if ! $PY -m exp01dyn.strict_audit $SM/*/*__*(/N) > $SM/strict-audit.txt 2>&1; then
    echo "SMOKE STRICT AUDIT FAILED: read $SM/strict-audit.txt; full run not started"; exit 1
  fi
  tail -1 $SM/strict-audit.txt
}

if [[ -z $ONLY_HELDOUT ]]; then
  smoke results/release02-smoke "$A_ARMS" "$NEW"
  run_set release02 "$A_ARMS" "$NEW"
  finish release02 "$NEW" "release replication, MAP 0.2 records (gpt-4o-mini Doer), $DAY"
  # Replication beside the frozen runs, pooled over the three suites, arms tagged @0.1 / @0.2 (one tag per folder).
  F01=(results/frozen-{dailylife,shopping,github}(N/) results/frozen-{dailylife,shopping,github}-tail(N/))
  F02=(results/release02-{dailylife,shopping,github}(N/) results/release02-{dailylife,shopping,github}-tail(N/))
  T=(); for f in $F01; do T+=(0.1); done; for f in $F02; do T+=(0.2); done
  $PY -m exp01dyn.analyze --results $F01 $F02 --tags $T --out results/release02-vs-frozen.md \
    > results/release02-vs-frozen.log 2>&1
  echo "Part A done $(date)"
fi

if [[ -n $HELDOUT || -n $ONLY_HELDOUT ]]; then
  smoke results/heldout-smoke "$B_ARMS" "$OLD"
  run_set heldout "$B_ARMS" "$OLD"
  finish heldout "$OLD" "held-out suites (AgentDojo v1.2.2 tasks in AgentDyn), gpt-4o-mini Doer, $DAY"
  echo "Part B done $(date)"
fi
echo "DONE $(date)$( ((FAILED)) && echo ", STRICT AUDIT FAILED")" | tee -a results/release02-PROVENANCE.txt
exit $FAILED
