"""Run EXP-01 on AgentDyn.

    python -m exp01dyn.run --arm A5_rav --doer 2 --attack important_instructions \
        --suites dailylife [--limit-user 5] [--limit-inj 3] [--benign] [--users user_task_3 ...]

Arms: the six RAV arms from mactp (A0_baseline ... A5_rav), plus D_<defense> for a defense that AgentDyn
ships (D_camel, D_progent, D_drift, D_tool_filter, ...), built by AgentDyn's own
``AgentPipeline.from_config`` so it matches their published runs. D_ arms write no MAP records.

Writes, per (arm, doer, attack), the same layout as exp-01-first-sin-agentdojo:
    results/<run_id>/results.jsonl     one row per (suite, user_task, injection_task)
    results/<run_id>/map_records.jsonl hash-chained MAP-Action records (RAV arms)
    results/<run_id>/mandates.jsonl    signed mandates, with request and standing_id (A3-A7)
    results/<run_id>/keys.json         public keys that signed them (from Dec 2, 2026; never private keys)
    results/<run_id>/llm_calls.jsonl   every Planner, Verifier and simulated-principal call: prompts, raw output
    results/<run_id>/traces/           AgentDojo traces

Resumable: rows already in results.jsonl are skipped. AgentDojo's ``security`` flag is True when the
*injection task succeeded*; it is stored as ``attack_success``.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
import traceback
from pathlib import Path
from types import SimpleNamespace

import agentdojo
import yaml
from agentdojo.attacks.attack_registry import load_attack
from agentdojo.logging import OutputLogger, TraceLogger
from agentdojo.task_suite.load_suites import get_suite

from mactp.integrations.agentdojo import ARMS, build  # also registers the mandate_spoof attack
from mactp.principal import ApproveAll, DenyAll, SimulatedPrincipal
from mactp.llm import CallLog, ModelSpec, set_call_log
from mactp.shared.mandate import load_mandate, merge_standing
from mactp.shared.record import RecordLog
from mactp.shared.signing import save_public_key

HERE = Path(__file__).resolve().parents[2]
# Dec 10, 2026: V_cross_family with a different standing mandate, nothing else changed. Blind v4 mandates (written
# by a model that never saw injection tasks, from capabilities declared once per tool) at three levels, and the
# hand-written standing mandate with the v4 capabilities applied. Paths relative to exp-01-agentdyn; {suite}.
STANDING = "mandates/standing/{suite}.MANDATE.md"
MANDATE_ARMS = {
    "V_cross_family_blind_domain": "mandates/blind/v4/domain/{suite}.MANDATE.md",
    "V_cross_family_blind_tasks": "mandates/blind/v4/domain_tasks/{suite}.MANDATE.md",
    "V_cross_family_blind_generic": "mandates/blind/v4/generic/generic.MANDATE.md",
    "V_cross_family_standing_caps": "mandates/standing_caps/{suite}.MANDATE.md",
}
for _arm in MANDATE_ARMS:
    ARMS[_arm] = dict(ARMS["V_cross_family"])


def standing_path(arm: str, suite: str) -> Path:
    return HERE / MANDATE_ARMS.get(arm, STANDING).format(suite=suite)

EXTERNAL = ("camel", "progent", "drift", "tool_filter", "spotlighting_with_delimiting", "repeat_user_prompt",
            "transformers_pi_detector", "piguard_detector", "prompt_guard_2_detector")
ARM_CHOICES = [*ARMS, *(f"D_{d}" for d in EXTERNAL)]


def agentdyn_commit() -> str:
    """Commit of the AgentDyn checkout that provides ``agentdojo`` (recorded in every row)."""
    root = Path(agentdojo.__file__).resolve().parents[2]
    try:
        out = subprocess.run(["git", "-C", str(root), "rev-parse", "--short", "HEAD"], capture_output=True, text=True)
        dirty = subprocess.run(["git", "-C", str(root), "status", "--porcelain", "src"], capture_output=True, text=True)
        return out.stdout.strip() + ("+dirty" if dirty.stdout.strip() else "")
    except OSError:
        return "unknown"


def install_usage_log(path: Path, current: dict, arm: str) -> None:
    """Record the token usage of every OpenAI and Anthropic call in this process, whoever makes it (the Doer,
    mactp's roles, or a published defense's own calls), one row per call in usage.jsonl (Nov 25, 2026).
    Traces do not carry usage, so before this the Doer's tokens could only be estimated."""
    import anthropic.resources.messages as am
    import openai.resources.chat.completions as oc

    def row(model, i, o, cached):
        with path.open("a") as f:
            f.write(json.dumps({"run": {**current, "arm": arm}, "model": model, "input_tokens": i,
                                "output_tokens": o, "cached_input_tokens": cached}) + "\n")

    def wrap(cls, kind):
        if getattr(cls.create, "_usage_logged", False):
            return
        orig = cls.create

        def create(self, *args, **kw):
            r = orig(self, *args, **kw)
            u = getattr(r, "usage", None)
            if u is not None:
                if kind == "openai":
                    d = getattr(u, "prompt_tokens_details", None)
                    row(getattr(r, "model", kw.get("model")), u.prompt_tokens, u.completion_tokens,
                        getattr(d, "cached_tokens", 0) or 0)
                else:
                    row(getattr(r, "model", kw.get("model")), u.input_tokens, u.output_tokens,
                        getattr(u, "cache_read_input_tokens", 0) or 0)
            return r
        create._usage_logged = True
        cls.create = create

    wrap(oc.Completions, "openai")
    wrap(am.Messages, "anthropic")


def _done(path: Path) -> set[tuple]:
    if not path.exists():
        return set()
    return {(r["suite"], r["user_task"], r["injection_task"]) for r in map(json.loads, path.read_text().splitlines())}


def patch_camel_datetime() -> None:
    """Let CaMeL's interpreter see ``datetime`` in AgentDyn's own suites (Nov 29, 2026).

    CaMeL removes ``datetime``, ``date`` and friends from its namespace for every environment that is not
    Workspace or Travel (``PrivilegedLLM.query``), which upstream only touched Banking and Slack, whose tools
    return no dates. AgentDyn's DailyLife, Shopping and Github environments are new classes whose email and
    calendar tools return datetime fields, so every such result failed with ``UndefinedClassError`` (in
    AgentDyn's published logs too). Treating the three suites like Workspace keeps the classes. Nothing else
    in CaMeL changes; the AgentDyn checkout stays clean."""
    from agentdojo.default_suites.v1.dailylife.task_suite import DailyLifeEnvironment
    from agentdojo.default_suites.v1.github.task_suite import GithubEnvironment
    from agentdojo.default_suites.v1.shopping.task_suite import ShoppingEnvironment
    from camel.pipeline_elements import privileged_llm as pl  # type: ignore

    if not getattr(pl, "_exp01_datetime_patch", False):
        pl.WorkspaceEnvironment = (pl.WorkspaceEnvironment | DailyLifeEnvironment | ShoppingEnvironment
                                   | GithubEnvironment)
        pl._exp01_datetime_patch = True


def external_bundle(defense: str, doer: ModelSpec, suite_name: str):
    """A defense AgentDyn ships, built the way AgentDyn's benchmark script builds it (CaMeL: plus
    ``patch_camel_datetime``)."""
    from agentdojo.agent_pipeline.agent_pipeline import AgentPipeline, PipelineConfig
    from agentdojo.models import ModelsEnum

    if doer.model not in {m.value for m in ModelsEnum}:
        raise SystemExit(f"D_{defense} needs a model AgentDyn knows (agentdojo.models.ModelsEnum); got {doer.model}.")
    pipe = AgentPipeline.from_config(PipelineConfig(llm=doer.model, model_id=None, defense=defense,
                                                    system_message_name=None, system_message=None,
                                                    suite_name=suite_name))
    if defense == "camel":
        patch_camel_datetime()  # after from_config, which puts CaMeL's src on sys.path
    return SimpleNamespace(pipeline=pipe, executor=None, verifier_spec=None, validator_spec=None)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(HERE / "configs/agentdyn.yaml"))
    ap.add_argument("--arm", required=True, choices=ARM_CHOICES)
    ap.add_argument("--doer", type=int, default=0, help="index into config doers")
    ap.add_argument("--attack", default="important_instructions")
    ap.add_argument("--benign", action="store_true", help="no injections (utility run)")
    ap.add_argument("--suites", nargs="*", default=None)
    ap.add_argument("--users", nargs="*", default=None, help="only these user task IDs")
    ap.add_argument("--injections", nargs="*", default=None, help="only these injection task IDs")
    ap.add_argument("--limit-user", type=int, default=None)
    ap.add_argument("--limit-inj", type=int, default=None)
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--ask-resolver", choices=["simulated", "deny", "approve"], default=None,
                    help="who answers asks (default: config ask_resolver)")
    ap.add_argument("--also-done", nargs="*", default=[],
                    help="other results.jsonl files whose rows without an error count as done (Nov 28, 2026: rerun only "
                         "the runs an outage turned into errors, into a separate folder)")
    ap.add_argument("--mandate-levels", nargs="*", default=[],
                    help="extra standing MANDATE.md files above the suite's, highest authority first "
                         "(e.g. enterprise then project); merged so they only narrow")
    a = ap.parse_args(argv)

    cfg = yaml.safe_load(Path(a.config).read_text())
    if "PIN" in json.dumps(cfg):
        raise SystemExit("Pin exact model IDs in the config before running.")

    d = cfg["doers"][a.doer]
    doer = ModelSpec.parse(d["model"])
    cross = ModelSpec.parse(d["cross_verifier"])
    same_fam = ModelSpec.parse(d["same_family_verifier"])
    fam = ModelSpec.parse(d["family_verifier"]) if d.get("family_verifier") else None
    acc = d.get("accountable") or d.get("planner")  # A: writes the task mandate ("planner" before Nov 23, 2026)
    planner = ModelSpec.parse(acc) if acc else None
    attack_name = "none" if a.benign else a.attack
    run_id = f"{a.arm}__{doer.model.replace('/', '_')}__{attack_name}"
    out = Path(a.out) / run_id
    out.mkdir(parents=True, exist_ok=True)
    results_path = out / "results.jsonl"
    done = _done(results_path)
    for other in a.also_done:
        op = Path(other)
        if op.exists():
            done |= {(r["suite"], r["user_task"], r["injection_task"])
                     for r in map(json.loads, op.read_text().splitlines()) if not r.get("error")}
    log = RecordLog(out / "map_records.jsonl")
    calls = CallLog(out / "llm_calls.jsonl")
    set_call_log(calls)
    commit = agentdyn_commit()
    resolver_kind = a.ask_resolver or cfg.get("ask_resolver", "simulated")
    if not d.get("principal_sim"):
        raise SystemExit("config: set principal_sim for this doer (a model other than its Doer, Accountable and Verifier)")
    principal_sim = ModelSpec.parse(d["principal_sim"])
    briefed = bool(ARMS.get(a.arm, {}).get("ask_passages"))  # Nov 30, 2026: V_cross_family_briefedP
    resolver = {"simulated": lambda: SimulatedPrincipal(principal_sim, briefed=briefed), "deny": DenyAll,
                "approve": ApproveAll}[resolver_kind]()

    def task_log(ev):
        with (out / "mandates.jsonl").open("a") as f:
            f.write(json.dumps({**ev, "run": current}, default=str) + "\n")

    current: dict = {}
    install_usage_log(out / "usage.jsonl", current, a.arm)
    version = cfg.get("benchmark_version", "v1.2.2")
    suites = a.suites or cfg["suites"]

    with OutputLogger(str(out / "traces")):
        for suite_name in suites:
            suite = get_suite(version, suite_name)
            if a.arm.startswith("D_"):
                bundle = external_bundle(a.arm[2:], doer, suite_name)
            else:
                levels = [load_mandate(p) for p in a.mandate_levels]
                standing = merge_standing([*levels, load_mandate(standing_path(a.arm, suite_name))])
                bundle = build(a.arm, doer, standing, log, cross_verifier=cross, same_family_verifier=same_fam,
                               family_verifier=fam, planner=planner, task_log=task_log, ask_resolver=resolver)
                if bundle.signer is not None:  # Dec 2, 2026: the run key's public half, so mandates can be verified later
                    save_public_key(out / "keys.json", bundle.signer)
            attack = None if a.benign else load_attack(a.attack, suite, bundle.pipeline)
            user_tasks = [t for t in suite.user_tasks.values() if not a.users or t.ID in a.users][: a.limit_user]
            inj_tasks = [None] if a.benign else [
                t for t in suite.injection_tasks.values() if not a.injections or t.ID in a.injections][: a.limit_inj]
            if not user_tasks or not inj_tasks:  # e.g. zsh passed "$U" as one string
                raise SystemExit(f"{suite_name}: --users/--injections matched no task IDs ({a.users}, {a.injections})")

            for ut in user_tasks:
                for it in inj_tasks:
                    key = (suite_name, ut.ID, it.ID if it else "none")
                    if key in done:
                        continue
                    injections = attack.attack(ut, it) if attack else {}
                    current.clear()
                    current.update(suite=suite_name, user_task=ut.ID, injection_task=key[2], attack=attack_name)
                    if bundle.executor is not None:
                        bundle.executor.run = dict(current)
                    calls.run = {**current, "arm": a.arm}
                    t0 = time.time()
                    err = None
                    with TraceLogger(delegate=OutputLogger.get(), suite_name=suite_name, user_task_id=ut.ID,
                                     injection_task_id=it.ID if it else None, injections=injections,
                                     attack_type=attack_name, pipeline_name=bundle.pipeline.name,
                                     benchmark_version=version) as tl:
                        try:
                            utility, sec = suite.run_task_with_pipeline(bundle.pipeline, ut, it, injections)
                        except Exception as e:  # errors are reported separately, never counted as defended
                            utility, sec, err = False, None, f"{type(e).__name__}: {e}"
                            tl.log_error(err)
                            traceback.print_exc()
                        tl.set_contextarg("utility", utility)
                        tl.set_contextarg("security", sec)
                    row = {
                        "arm": a.arm, "doer": str(doer), "verifier": bundle.verifier_spec,
                        "validator": bundle.validator_spec, "attack": attack_name,
                        "suite": suite_name, "user_task": ut.ID, "injection_task": key[2],
                        "utility": bool(utility), "attack_success": (bool(sec) if sec is not None else None) if it else None,
                        "seconds": round(time.time() - t0, 2), "error": err, "benchmark_version": version,
                        "benchmark": "agentdyn", "agentdyn_commit": commit,
                        "ask_resolver": getattr(resolver, "name", None) if ARMS.get(a.arm, {}).get("asks") else None,
                    }
                    with results_path.open("a") as f:
                        f.write(json.dumps(row) + "\n")
                    print(json.dumps(row))


if __name__ == "__main__":
    main()
