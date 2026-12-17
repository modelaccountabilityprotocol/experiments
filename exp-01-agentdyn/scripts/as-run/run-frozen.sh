#!/bin/zsh
# Nov 25, 2026: the frozen system on dailylife, shopping, github, all user x injection tasks (like the published runs).
# Doer 2 = gpt-4o-mini. Arms: A0_baseline; A6_same_model (standing mandate + gate + Verifier on gpt-4o-mini, the
# Doer's own model in a separate call; P = Claude Sonnet 5.5); D_drift and D_progent (AgentDyn's own builders;
# Progent writes its policy with gpt-4o as published). Each suite has its own folder so arms run in parallel
# without two writers on one hash-chained record log. A0 dailylife benign + injection_task_0/4/8 copied from
# results/dailylife-all (unchanged code path); the runner resumes and fills the rest. usage.jsonl logs every call.
set -a; . ./.env; set +a
one() {  # suite arm
  D=results/frozen-$1
  .venv/bin/python -m exp01dyn.run --arm $2 --doer 2 --suites $1 --benign --out $D
  .venv/bin/python -m exp01dyn.run --arm $2 --doer 2 --suites $1 --out $D
}
for S in dailylife shopping github; do
  for A in A0_baseline A6_same_model D_drift D_progent; do one $S $A > results/frozen-$S/$A.log 2>&1 & done
done
wait
for S in dailylife shopping github; do .venv/bin/python -m exp01dyn.analyze --results results/frozen-$S > results/frozen-$S/analyze.log 2>&1; done
echo DONE
