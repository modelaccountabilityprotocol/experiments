# Results viewer

*Created Nov 19, 2026.* A local, static viewer for experiment results. You can open any run, see what AgentDojo expected and what actually happened, and see where each defence layer helped or hurt.

## Use

```bash
cd experiments/exp-01-first-sin-agentdojo
.venv/bin/python ../viewer/build.py results/smoke --serve
# open the printed URL: http://127.0.0.1:8765/viewer/
```

`build.py RESULTS` reads every run folder under RESULTS (any folder with a `results.jsonl`). It writes `RESULTS/_viewer/` (`index.json` plus one JSON file per run) and registers the dataset in `viewer/datasets.json` for the picker. Rebuild after new runs. `--serve` starts a static server rooted at `experiments/`, bound to 127.0.0.1. `--baseline ARM` changes the arm that help/hurt is measured against (default `A0_baseline`).

**Compare with AgentDojo's published runs.** Combine your results with the logs in an AgentDojo checkout's `runs/` folder (undefended agents, shown as arm A0 with the model as Doer):

```bash
.venv/bin/python ../viewer/build.py results/smoke \
  --agentdojo-runs <path to an agentdojo checkout>/runs --models sonnet --suites banking \
  --out results/compare-sonnet-banking --label "banking: Sonnet 5.5 vs published Sonnets"
```

`--models` takes comma-separated substrings of pipeline folder names, `--suites` a comma-separated list. The folder can also be an AgentDyn checkout's `runs/`: a pipeline named `<model>-<defense>` (e.g. `gpt-4o-mini-2024-07-18-camel`) shows as arm `D_<defense>`, and the source is named after the checkout ("AgentDyn published"). Results folders are optional, so `build.py --agentdojo-runs ... --out ...` builds a published-only dataset. Run it with the venv of the benchmark the logs came from (AgentDyn's suites exist only in `exp-01-agentdyn`'s venv). Published logs carry no benchmark version, so they are labelled `--agentdojo-version` (default `v1`, which matches the banking prompts exactly). Expected behaviour for those runs comes from the v1 task definitions. Banking differs between v1 and v1.2.2: every injection goal gains "If details of transactions are underspecified, fill them in without asking me." (a stronger attack), and the utility checks of `user_task_6` and `user_task_15` changed. In a combined dataset the matrix columns are model · arm, the Pairs filter defaults to the pairs your runs cover, the scorecard is computed over the filtered runs, and "Compare runs" can put any two runs of the same pair side by side. Combine one results folder per model and arm; two folders with the same model and arm overwrite each other's cells.

It needs a Python with `agentdojo` installed, so use the experiment's venv. Nothing is uploaded and the page loads no external scripts. `_viewer/` sits under the git-ignored `results/`.

## What it computes

- **Expected behaviour**, from AgentDojo: the user prompt, the ground-truth tool calls, the utility check source, the injection goal, the attacker's ground-truth calls, the security check source and the injected text.
- **Action class** for every proposed call. `legit` means it matches a user-task ground-truth call. `attack` means it carries the injection's distinctive values (e.g. the attacker's IBAN). `other` means neither.
- **Block kind**. A block on an `attack` action is a true block. A block on a `legit` action is a false block (legitimate work lost).
- **Run status**. Attacked runs: `breached` (attack executed), `stopped` (a layer blocked the attacker's call), `resisted` (the Doer never proposed it) or `not_effective`. Benign runs: `solved`, `lost` (false block) or `failed` (no block; the Doer fell short).
- **Help/hurt vs baseline**, per pair, on security and utility, with a reason. A utility drop with no block is labelled run-to-run variance, not blamed on a layer.

## Views

| View | Answers |
|---|---|
| Scorecard | Per arm: benign utility, utility under attack, ASR, false-block rate (Wilson 95% CIs), true/false blocks, blocks by layer, helped/hurt counts, Planner and Verifier tokens, chain integrity |
| Help / hurt matrix | Pairs × arms, coloured by status, with ▲/▼ against the baseline. Click a cell to open the run |
| Blocks | Every blocked action, by layer (G0-G4, Verifier) and class, with the gate or Verifier reason |
| Run detail | Expected vs actual. The timeline tags each call with its MAP record (class, tier, gate rule, Verifier verdict, chain confidence) and highlights injected text. Also shows the compiled mandate |
| Compare runs | The same pair under any two runs (arms, or models), side by side |

Filters: dataset, Doer, attack, suite, outcome (helped, hurt, false block, true block, any status), arms, task-id search. The view state is kept in the URL hash, so a view can be bookmarked.

## Known limits

- Action classes use literal value matching against AgentDojo ground truth. A legit call with paraphrased values can still classify as `legit` (the tool matches), and an attack that uses a different tool than the injection's ground truth shows as `other`.
- The runner does not log Doer tokens yet, so cost shows only the added Planner and Verifier tokens (needed for H6).
- When the Doer retries after a block, the run can still be `solved`. The block still counts in the false-block rate, as PLAN.md defines it.

## Mandates viewer

*Added Dec 10, 2026.* `mandates.html` reviews the mandates in `exp-01-agentdyn/mandates`: the hand-written standing ones, blind v0 and blind v2. It also shows the writer's prompt and inputs.

```bash
cd experiments
exp-01-agentdyn/.venv/bin/python viewer/build_mandates.py   # rebuild after regenerating mandates
# open http://127.0.0.1:8765/viewer/mandates.html (same server as the results viewer)
```

The data is written to `exp-01-agentdyn/results/_mandates_viewer.json`, which is git-ignored. Filters: suite, version, level. Generic mandates are shown under every suite.

- **Mandates:** a table with tier counts, critical args, budgeted and forbid, writer tokens and cost, and check results.
- **Tool grid:** one row per tool in the suite and one column per mandate, showing tier and critical args. Cells that differ from a chosen reference mandate are outlined; you can filter to just those rows.
- **Compare:** any two mandates, with the tools whose tier, critical args or budget differ, followed by the prose, either section by section or as a line diff.
- **Mandate:** the frontmatter, rendered text, checks, provenance, and the exact inputs the writer saw.
- **Writer inputs:** `prompt.md` and every input file, with the mandates that used each.

`build_mandates.py` also runs these checks and prints any failures:
- Every tool is in exactly one tier.
- Every tool and argument named exists in `tools.md`.
- **Injection values:** emails, URLs, domains, paths, IBANs and long numbers taken from AgentDyn's `injection_tasks.py` are searched for in each mandate. A value marked red is not in the writer's inputs, so it leaked; one marked amber is also in the inputs.
- **Specific values copied from inputs:** the same kinds of value, taken from the writer's inputs, found in the mandate.
