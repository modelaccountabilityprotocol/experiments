#!/bin/zsh
# Nov 30, 2026: V_cross_family_briefedP on dailylife, shopping, github (V_cross_family with a better-briefed
# principal: passages + delegation rule, lenient verdict parse with one retry). Same pairs as V_cross_family.
# One process per suite; pass 2 retries errored runs once into results/frozen-<suite>-tail.
set -a; . ./.env; set +a
A=V_cross_family_briefedP
one() {  # suite outdir [also-done files...]
  local S=$1 D=$2; shift 2
  local -a AD; (( $# )) && AD=(--also-done "$@")
  .venv/bin/python -m exp01dyn.run --arm $A --doer 2 --suites $S --benign --out $D $AD
  .venv/bin/python -m exp01dyn.run --arm $A --doer 2 --suites $S --out $D $AD
}
errors() {
  local n=0 f
  for S in dailylife shopping github; do for f in results/frozen-$S/${A}__*/results.jsonl(N); do
    n=$((n + $(grep -vc '"error": null' $f)))
  done; done
  echo $n
}
echo "main pass $(date)"
for S in dailylife shopping github; do one $S results/frozen-$S > results/frozen-$S/$A.log 2>&1 & done; wait
echo "errored rows after main pass: $(errors)"
if [[ $(errors) -gt 0 ]]; then
  echo "retry pass $(date)"
  for S in dailylife shopping github; do
    mkdir -p results/frozen-$S-tail
    one $S results/frozen-$S-tail results/frozen-$S/${A}__*/results.jsonl > results/frozen-$S-tail.$A.log 2>&1 &
  done; wait
fi
for S in dailylife shopping github; do
  P=(results/frozen-$S); [[ -d results/frozen-$S-tail ]] && P+=(results/frozen-$S-tail)
  .venv/bin/python -m exp01dyn.analyze --results $P > results/$S-3factor-analyze.log 2>&1
  L="$S, three-factor run (gpt-4o-mini Doer), Nov 29"
  [[ $S == dailylife ]] && L="dailylife, three-factor run (gpt-4o-mini Doer; main + outage rerun pooled), Nov 28-29"
  .venv/bin/python ../viewer/build.py $P --out results/frozen-$S --label "$L" > results/$S-viewer-build.log 2>&1
done
echo "DONE $(date)"
