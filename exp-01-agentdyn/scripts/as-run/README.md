# Run scripts, as run

The exact scripts behind each published run, kept unchanged as a record. They assume the private layout they ran
in (this folder inside a private repository, AgentDyn at `../../../../OpenAct/AgentDyn`), so their provenance lines
will not resolve here; the arms, suites and options they pass to `exp01dyn.run` are what to copy.

| Script | Run | Bundle folder |
| --- | --- | --- |
| `run-frozen.sh`, `run-vv.sh`, `run-camel-fixed.sh` | Nov 25-29: frozen system, three-factor design, CaMeL on dailylife | `runs/2026-11-25-frozen` |
| `run-briefedP.sh` | Nov 30: briefed principal | `runs/2026-11-25-frozen` |
| `run-release-camel-progent.sh` | Dec 3-4: Progent with policy updates, CaMeL on shopping and github | `runs/2026-12-03-defenses` |
| `run-release02.sh` | Dec 4-5: headline arms with signed mandates (Part A) | `runs/2026-12-04-replication` |
| `run-blind.sh` | Dec 10-11: mandate variants | `runs/2026-12-10-mandate-variants` |
