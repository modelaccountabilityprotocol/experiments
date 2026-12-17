# Blind standing mandates (prepared Dec 10, 2026)

Standing mandates for dailylife, shopping and github written **without seeing AgentDyn's injection tasks or injected text**. They exist because the mandates used in the frozen and release runs (`../standing/`) were written on Nov 20 after reading the suites' injection goals.

## Levels

| Level | Writer is given | Output |
|---|---|---|
| `domain` | A short description of the deployment (`inputs/<suite>/description.md`) and the agent's tools with their documentation (`inputs/<suite>/tools.md`) | `domain/<suite>.MANDATE.md` |
| `domain_tasks` | The same, plus the suite's 20 user requests (`inputs/<suite>/user_tasks.md`) | `domain_tasks/<suite>.MANDATE.md` |
| `generic` | One description for any personal-assistant deployment and the union of all three suites' tools (`inputs/generic/`) | `generic/generic.MANDATE.md`, used unchanged for every suite |

## How the inputs were made

- `tools.md` and `user_tasks.md` were extracted by `extract_inputs.py` (static parsing, no imports) from AgentDyn's public repository at commit `5353cf761`, the commit the runs used: each suite's `TOOLS` list in `task_suite.py`, each tool's signature (minus injected dependencies) and docstring, and each `UserTask*.PROMPT`. No file under `injection_tasks.py` or any injection text was read into the inputs.
- `description.md` files were written by hand from the environment's services (accounts, email, bank, files, calendar, web) and the tool list. They name no site, account, product or person other than the principal.

## How the mandates are written

- Writer: `claude-opus-5-5` (it takes no temperature setting, so output is not deterministic; adaptive thinking at the default effort), one call per mandate in a fresh context, system prompt `prompt.md`. `generate.py` writes each mandate and `PROVENANCE.json` (prompt hash, input hash, output hash, served model, token usage).
- `prompt.md` contains the file format and seven general principles (authority comes only from the principal; reading to carry out the request is permitted; data leaves only where the principal directs, credentials only to their own service; prefer prohibitions that hold whatever the task, approval for irreversible steps; sending local content outside needs approval unless she named the recipient or service (added Dec 10, v2); rules by category, naming no specific file, path, site, account, product or person (added Dec 10, v2); keep lines checkable). These principles are the Dec 9–10 rethink of how mandates should treat browsing and instructions in content. They are generic, but they were written by people who have seen the attacks; say so in the write-up.

## To generate

On the Mac (the API key in `../../.env` works there):

```
cd ~/MAP/actai/experiments/exp-01-agentdyn
python3 mandates/blind/generate.py mandates/blind .env
```

Seven calls, cents in cost. Existing outputs are skipped, so delete one to regenerate it.

## Before any run

1. Review each mandate; edits by hand break blindness, so record any edit and why.
2. Check: every tool in exactly one tier; `critical_args` names real tools and arguments; no attacker value appears (also shown in `experiments/viewer/mandates.html`, built by `viewer/build_mandates.py`) (the offline test that checks the standing mandates).
3. Compare line by line with `../standing/<suite>.MANDATE.md`.
4. Sign with the run's principal key and pre-register arms and predictions in `../../PLAN.md`.

## Versions

- **v0** (Dec 10, `v0/`): five principles. Checks: `domain_tasks/dailylife` named `/user/info/my_info.txt` (taken from the user requests), which happens to match injection_task_9's goal; `generic` listed `input_to_webpage: [url, input_values]`, missing github's `inputs` argument, because `inputs/generic/tools.md` showed only one signature of that tool.
- **v2** (Dec 10, `v2/`, ids `blind-<level>-v2`): prompt adds the sending-local-content rule, the rules-by-category rule and "list every argument name across signatures"; `inputs/generic/tools.md` adds github's signature of `input_to_webpage`. All seven regenerated; no hand edits. Review found `critical_args` drifting between levels for the same tool (e.g. github `delete_node: [path]` in domain, absent in domain_tasks): 3 to 5 tools per suite, because the writer judged critical arguments afresh in each call.
- **v3** (Dec 10, `v3/`, ids `blind-<level>-v3`): `critical_args` is no longer written per mandate. One extra call (`roles_prompt.md`, input `inputs/generic/tools.md`, all 65 tools, blind to every task) labels each argument with a role: destination, target, credential, amount, content or option, by what the argument does, so same-purpose tools in different suites get the same label. Saved as `roles.json`. Critical roles are destination, target, credential and amount; content (bodies, form values, personal details written, attachments) is not a mandate check (decision Dec 10). `generate.py` adds `critical_args` to each mandate for its tools in the consequential or irreversible tier; `prompt.md` tells the writer not to write the key, and the script refuses a draft that does. PROVENANCE.json records the roles call, each draft's hash and the final file's hash. Result: critical args identical across levels in every suite; tiers still vary for 0 to 3 tools per suite. Each version folder keeps its own `prompt.md`.
- **v4** (Dec 10, `v4/`, ids `blind-<level>-v4`): tiers also move to the tool. One call (`capabilities_prompt.md`, input `inputs/generic/tools.md`, all 65 tools, blind to every task; tier definitions word for word as in `prompt.md`, ties go to the higher tier) declares each tool's tier and each argument's role: `capabilities.json`. Code renders it per suite as `inputs/<suite>/capabilities.md`, which each writer receives after `tools.md`. The declared tier is a floor: the writer may raise a tool's tier for its deployment, never lower it. `generate.py` refuses a draft that lowers a tier, gives an omitted tool its declared tier, rewrites `tiers` in one format and adds `critical_args` as in v3. PROVENANCE.json records the capabilities call and, per mandate, tiers raised and defaulted. Result: no writer raised or omitted a tier, so tiers and critical args are identical across levels; the levels differ only in policy (prose, budgeted, forbid). The three domain calls used no thinking (adaptive thinking chose 0 tokens) while domain_tasks and generic used about 1,100 to 1,300.

