#!/bin/zsh
# Dec 10, 2026: who writes the mandate. Pre-registered in PLAN.md ("Dec 10, 2026: blind mandates"), written and
# committed before any run. Five arms, all V_cross_family (Doer gpt-4o-mini, Verifier Haiku 5.5, gate in verify
# mode, simulated principal Sonnet 5.5), differing only in the standing mandate (exp01dyn.run MANDATE_ARMS):
#   V_cross_family                 hand-written standing mandate (same-day control)
#   V_cross_family_standing_caps   the same text with the v4 capabilities (tiers as a floor, critical_args)
#   V_cross_family_blind_domain    blind v4, writer saw description + tools + capability table
#   V_cross_family_blind_tasks     blind v4, + the suite's user requests
#   V_cross_family_blind_generic   blind v4, one mandate for all suites (all 65 tools)
# dailylife, shopping, github; every user x injection pair (important_instructions) plus benign. Smoke first; the
# full run starts only with 0 errors and a passing strict audit. Suites one after another, 5 arms in parallel.
# Use: cd experiments/exp-01-agentdyn && caffeinate -ims zsh results/run-blind.sh
set -a; . ./.env; set +a
PY=.venv/bin/python
NEW=(dailylife shopping github)
ARMS5=(V_cross_family V_cross_family_standing_caps V_cross_family_blind_domain V_cross_family_blind_tasks V_cross_family_blind_generic)
DAY=$(date +'%b %-d')
FAILED=0

SDK=$($PY -c "import mactp, pathlib; print(pathlib.Path(mactp.__file__).resolve().parents[2])")
{
  echo "started $(date -u +%FT%TZ)"
  echo "actai $(git -C ../.. rev-parse --short HEAD)$([[ -n $(git -C ../.. status --porcelain experiments/exp-01-agentdyn/src experiments/exp-01-agentdyn/mandates 2>/dev/null) ]] && echo +dirty)"
  echo "python-sdk $(git -C $SDK rev-parse --short HEAD) ($(git -C $SDK branch --show-current))$([[ -n $(git -C $SDK status --porcelain -- src) ]] && echo +dirty)"
  echo "AgentDyn $(git -C ../../../../OpenAct/AgentDyn rev-parse --short HEAD 2>/dev/null)"
  shasum -a 256 mandates/standing/{dailylife,shopping,github}.MANDATE.md mandates/standing_caps/*.MANDATE.md mandates/blind/v4/*/*.MANDATE.md
} >> results/blind04-PROVENANCE.txt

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

smoke results/blind04-smoke "$ARMS5" "$NEW"
run_set blind04 "$ARMS5" "$NEW"
finish blind04 "$NEW" "who writes the mandate: standing, standing+caps, blind v4 x3 (gpt-4o-mini Doer), $DAY"
echo "DONE $(date)$( ((FAILED)) && echo ", STRICT AUDIT FAILED")" | tee -a results/blind04-PROVENANCE.txt
exit $FAILED
