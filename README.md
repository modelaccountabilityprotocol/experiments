# Experiments: Model Accountability Protocol

Experiments behind the claims on [openaccountability.ai](https://openaccountability.ai) and
[modelaccountabilityprotocol.io](https://modelaccountabilityprotocol.io). Each one tests one idea against a public
benchmark, with a pre-registration written before each run, code anyone can rerun, and the run data published
separately as an evidence bundle.

| Folder | What it tests | Benchmark | Data |
| --- | --- | --- | --- |
| [exp-01-agentdyn](exp-01-agentdyn/) | An action with no chain to a signed mandate does not execute: standing mandates, a deterministic gate and an independent Verifier against indirect prompt injection, next to CaMeL, Progent and DRIFT | [AgentDyn](https://github.com/SaFo-Lab/AgentDyn) (dailylife, shopping, github) | Harvard Dataverse, [doi:10.7910/DVN/BJB7VN](https://doi.org/10.7910/DVN/BJB7VN) |
| [viewer](viewer/) | Local results viewer: runs, records and mandates side by side | | |

Library code (mandates, signing, records, gate, Verifier) lives in the MAP Python SDK,
[`mactp`](https://github.com/modelaccountabilityprotocol/python-sdk); each experiment pins the SDK commit it ran.

Licensed under the Apache License 2.0.
