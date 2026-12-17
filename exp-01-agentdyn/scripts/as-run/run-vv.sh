#!/bin/zsh
# Nov 28, 2026: the V / V&V run (PLAN.md, "Nov 28, 2026: V vs V&V run"). Six arms on dailylife, shopping, github,
# every user x injection task plus benign, important_instructions, Doer 2 = gpt-4o-mini. Written into the same
# results/frozen-<suite> folders as A0, A6_same_model, D_drift and D_progent (Nov 25), so every comparison is paired
# on the same tasks. One process per (suite, arm): no two writers share a hash-chained record log.
# Run results/run-vv-probe.sh first. Use: caffeinate -i zsh results/run-vv.sh
set -a; . ./.env; set +a
one() {  # suite arm
  D=results/frozen-$1
  .venv/bin/python -m exp01dyn.run --arm $2 --doer 2 --suites $1 --benign --out $D
  .venv/bin/python -m exp01dyn.run --arm $2 --doer 2 --suites $1 --out $D
}
for S in dailylife shopping github; do
  for A in V_same_model V_same_family V_cross_family VV_same_model VV_cross_family Val_cross_family; do
    one $S $A > results/frozen-$S/$A.log 2>&1 &
  done
done
wait
.venv/bin/python -m exp01dyn.analyze --results results/frozen-dailylife results/frozen-shopping results/frozen-github \
  --out results/vv-pooled-summary.md > results/vv-pooled-analyze.log 2>&1
for S in dailylife shopping github; do .venv/bin/python -m exp01dyn.analyze --results results/frozen-$S > results/frozen-$S/analyze.log 2>&1; done
echo DONE
