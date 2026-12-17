#!/bin/zsh
# Nov 29, 2026: D_camel rerun on dailylife after two fixes. (1) pydantic-ai pinned to 0.2.12, CaMeL's own lock:
# with 1.30.1 every query_ai_assistant call failed with UserError (result_type removed), so the quarantined LLM
# never ran. (2) run.py patch_camel_datetime: CaMeL dropped datetime for non-Workspace/Travel envs, so every
# dailylife / shopping / github email or calendar result failed with UndefinedClassError (also in AgentDyn's
# published logs). The broken Nov 28 runs are in results/_archive/camel-broken-qllm-nov28. D_ arms write no
# MAP records, so 5 processes split by user task share one folder.
set -a; . ./.env; set +a
D=results/frozen-dailylife
part() {
  .venv/bin/python -m exp01dyn.run --arm D_camel --doer 2 --suites dailylife --benign --users $@ --out $D
  .venv/bin/python -m exp01dyn.run --arm D_camel --doer 2 --suites dailylife --users $@ --out $D
}
i=0
for k in 0 4 8 12 16; do
  part user_task_$k user_task_$((k+1)) user_task_$((k+2)) user_task_$((k+3)) > $D/D_camel.$i.log 2>&1 &
  i=$((i+1))
done
wait
.venv/bin/python -m exp01dyn.analyze --results $D results/frozen-dailylife-tail > results/dailylife-analyze-camelfix.log 2>&1
echo DONE
