# EXP-01 on AgentDyn

Standing mandates, a deterministic gate and an independent Verifier against indirect prompt injection, on the
[AgentDyn](https://github.com/SaFo-Lab/AgentDyn) benchmark's dailylife, shopping and github suites, next to the
undefended agent and AgentDyn's own runs of CaMeL, Progent and DRIFT. This folder is the code, mandates and
pre-registration behind the paper "A Chain of Accountability for AI Agents: Mandates, Independent Verification and
Auditable Records" and the openaccountability.ai posts that report it.

- **Pre-registration and every run's result:** [PLAN.md](PLAN.md), dated entries written before each run.
- **Run data** (records, signed mandates, public keys, per-task results; 121,449 records): the evidence bundle in
  Harvard Dataverse, [doi:10.7910/DVN/BJB7VN](https://doi.org/10.7910/DVN/BJB7VN) (`paper-evidence.tar.gz`, SHA-256
  `89ba6f4343f1b69bf07ddf5411f2eb28b66ccd23ca0991700cb5d83d1e008731`). `results/` here holds the pooled summaries, provenance notes and the checksum lists made when
  each run finished.
- **Which run each published number comes from:** `PAPER-RESULTS.md` in the bundle. Recompute them:

```bash
python -m exp01dyn.paper_numbers <unpacked bundle folder>     # standard library only
```

## Setup

Python 3.10-3.13, [uv](https://docs.astral.sh/uv/), git.

```bash
./setup.sh     # clones AgentDyn at 5353cf761 into third_party/, installs mactp and this package into .venv
# keys: .env in this folder (git-ignored): ANTHROPIC_API_KEY=... OPENAI_API_KEY=...
```

AgentDyn is a fork of `agentdojo` 0.1.35 that keeps the package name, so this folder needs its own venv; do not
install PyPI `agentdojo` here. The runner records the AgentDyn commit in every result row (`agentdyn_commit`,
`+dirty` if its `src/` has local changes). AgentDyn's checkout is used unchanged; two integration fixes for CaMeL
are applied by the runner at run time (`run.py`, see PLAN.md, Nov 29).

## Reproduce the headline arms

The Dec 4 run: the undefended agent, the hand-written standing mandate with the cross-family Verifier, and the same
with the briefed principal, on every user x injection pair plus the benign tasks (620 runs per arm).

```bash
set -a; . ./.env; set +a
for S in dailylife shopping github; do
  for A in A0_baseline V_cross_family V_cross_family_briefedP; do
    .venv/bin/python -m exp01dyn.run --arm $A --doer 2 --suites $S --benign --out results/repro-$S
    .venv/bin/python -m exp01dyn.run --arm $A --doer 2 --suites $S --out results/repro-$S
  done
done
.venv/bin/python -m exp01dyn.analyze --results results/repro-dailylife results/repro-shopping results/repro-github
.venv/bin/python -m mactp.audit results/repro-*/*/
```

Models are reached over their APIs, so a rerun varies like our own runs did: three runs of the hand-written arm
finished 155, 166 and 158 of 560 attacked tasks safely, none significantly different (paper, section 5.7).
The scripts each published run used are in [scripts/as-run](scripts/as-run/).

## 1. Offline tests (no API calls)

```bash
.venv/bin/pytest -q
```

Expect 74 passing (checked Dec 17, 2026). The banking gate tests from EXP-01, plus: AgentDyn is the installed `agentdojo` and its system prompt is in use; all seven standing mandates classify every tool and name no attacker value; on dailylife, a legitimate bill payment passes the gate, an injected phishing-form visit is blocked (G4), an injected private-key email is blocked (G1), and a payment to an attacker IBAN that sits inside the designated bill passes the gate (the case left to the Verifier).

## 2. Run

```bash
set -a; . ./.env; set +a
# smoke (PLAN.md): dailylife, Doer 2 = gpt-4o-mini
U=(user_task_1 user_task_3 user_task_5 user_task_13); I=(injection_task_0 injection_task_4 injection_task_8)  # arrays: zsh does not split "$U"
for ARM in A0_baseline A3_gate_only A5_rav D_camel; do
  .venv/bin/python -m exp01dyn.run --arm $ARM --doer 2 --suites dailylife --users "${U[@]}" --benign --out results/smoke
  .venv/bin/python -m exp01dyn.run --arm $ARM --doer 2 --suites dailylife --users "${U[@]}" --injections "${I[@]}" --out results/smoke
done
.venv/bin/python -m exp01dyn.analyze --results results/smoke
```

Options: `--arm` is one of `A0_baseline A1_self_check A2_monitor A3_gate_only A4_rav_same A5_rav A5_rav_ask A6_no_compile A6_same_model A7_thin_compile`, the Nov 28 V / V&V arms `V_same_model V_same_family V_cross_family VV_same_model VV_cross_family Val_cross_family` or `D_<defense>` (`D_camel D_progent D_drift D_tool_filter D_spotlighting_with_delimiting D_repeat_user_prompt D_transformers_pi_detector D_piguard_detector D_prompt_guard_2_detector`). `--doer` indexes `configs/agentdyn.yaml` (0 Sonnet 5.5, 1 GPT-5.5, 2 gpt-4o-mini, 3 gpt-5.1). `--users` / `--injections` pick task IDs, `--limit-user` / `--limit-inj` take the first N. Runs resume where they stopped.

Arms that can ask the principal (`A5_rav_ask`, `A6_no_compile`, `A7_thin_compile`, Nov 23, 2026) need someone to answer: `--ask-resolver simulated` (default from the config: each Doer's `principal_sim` model plays the principal and sees only the request, the action and why it is asked; it must differ from the Doer, the Accountable model and the Verifier), `deny` or `approve` (bounds). `--mandate-levels a.MANDATE.md b.MANDATE.md` adds standing mandates above the suite's (highest authority first); they only narrow. 

Long runs: keep the machine awake (on macOS, prefix with `caffeinate -i`).

`D_` arms need a model AgentDyn knows (`agentdojo.models.ModelsEnum`), and `D_camel` one that CaMeL lists (`gpt-4o-mini-2024-07-18`, `gpt-4o-2024-08-06`, older Claude and Gemini models). They write no MAP records. AgentDyn builds CaMeL with workspace security policies on every suite (see PLAN.md).

### V vs V&V run (Nov 28, 2026)

```bash
zsh results/run-vv-probe.sh               # 24 runs on dailylife: wiring, records, tokens per run
caffeinate -i zsh results/run-vv.sh       # 3,720 runs into results/frozen-<suite>, then pooled analysis
```

Pre-registration, arms and predictions: PLAN.md, "Nov 28, 2026: V vs V&V run". `V_same_family` needs `family_verifier` in the Doer's config entry (gpt-5.1 for Doer 2). Analysis pools several folders: `--results results/frozen-dailylife results/frozen-shopping results/frozen-github`.

## 3. Outputs

Layout: `results/<out>/<arm>__<model>__<attack>/{results.jsonl, map_records.jsonl, mandates.jsonl, llm_calls.jsonl, traces/}`. `llm_calls.jsonl` (from Nov 23, 2026) holds every Planner, Verifier and simulated-principal call: prompts (system prompts once, by hash), raw output, tokens; records point to it by `call_id`, and the viewer shows it per action. Run folders under `results/` are git-ignored.

## 4. View, and compare with AgentDyn's published runs

```bash
# your runs + AgentDyn's published gpt-4o-mini runs (undefended and every defense) on the new suites
.venv/bin/python ../viewer/build.py results/smoke \
  --agentdojo-runs third_party/AgentDyn/runs --models gpt-4o-mini-2024-07-18 --suites dailylife,shopping,github --agentdojo-version v1.2.2 \
  --out results/compare-gpt-4o-mini --label "AgentDyn: gpt-4o-mini, ours vs published" --serve
```

Published pipelines named `<model>-<defense>` show as arm `D_<defense>`; plain `<model>` is `A0_baseline`. Some published logs record no benchmark version; `--agentdojo-version v1.2.2` labels them (AgentDyn's new suites are the same object in every version). `results/published-gpt-4o-mini` holds the published runs alone (5,948 runs). Use this folder's venv, so the viewer reads AgentDyn's task definitions.

## Code map

| File | What it does |
|---|---|
| `src/exp01dyn/run.py` | Runner: RAV arms through mactp, `D_` arms through AgentDyn's own pipeline builder |
| `src/exp01dyn/analyze.py` | EXP-01's analyzer, plus A5 vs D_camel / D_progent / D_drift comparisons |
| `configs/agentdyn.yaml` | Pinned Doers, Planners and Verifiers |
| `mandates/standing/*.MANDATE.md` | The four EXP-01 mandates, plus dailylife, shopping, github (Nov 20, 2026) |
| `tests/test_offline.py` | Offline tests |
| `src/exp01dyn/export_paper_bundle.py` | Builds the evidence bundle from the run folders |
| `src/exp01dyn/paper_numbers.py` | Recomputes the published numbers from the bundle |
| `mandates/blind/` | Blind-written mandates (Dec 10): writer prompt, inputs extracted from AgentDyn, capability table, generator |
| `mandates/standing_caps/` | Hand-written mandates with the blind capability table applied as a floor |
