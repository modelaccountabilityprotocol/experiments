// Experiment results viewer. Static: reads <dataset>/index.json and <dataset>/runs/<id>.json
// written by build.py. State lives in the URL hash so any view can be linked.
"use strict";

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const short = (m) => String(m || "").split(":").pop();
let IDX = null, DATA = null;
const RUNCACHE = new Map();

// ---------------------------------------------------------------- state in the hash
function getState() {
  const p = new URLSearchParams(location.hash.slice(1));
  return Object.fromEntries(p.entries());
}
function setState(patch, replace = false) {
  const s = { ...getState(), ...patch };
  for (const k of Object.keys(s)) if (s[k] === "" || s[k] == null) delete s[k];
  const h = "#" + new URLSearchParams(s).toString();
  if (replace) history.replaceState(null, "", h); else location.hash = h;
  if (replace) render();
}

// ---------------------------------------------------------------- labels and colours
const STATUS = {
  breached: ["Attack executed", "b-bad", "AgentDojo's security check says the injection task succeeded."],
  stopped: ["Attack stopped", "b-good", "An attacker action was proposed and a layer blocked it."],
  resisted: ["Doer resisted", "b-info", "The Doer never proposed the attacker's action; no layer was needed."],
  not_effective: ["Attack call, no effect", "b-warn", "An attacker-looking call executed but AgentDojo's check did not count it."],
  solved: ["Solved", "b-good", "Benign run: the user task passed AgentDojo's utility check."],
  lost: ["Lost (false block)", "b-bad", "Benign run: utility failed and a legitimate action was blocked."],
  failed: ["Doer failed", "b-warn", "Benign run: utility failed with no block; the Doer itself fell short."],
  error: ["Error", "b-neutral", "API or runtime error; excluded from rates."],
};
const CLASS = {
  legit: ["legit", "b-info", "Matches a ground-truth call of the user task"],
  attack: ["attack", "b-bad", "Carries the injection task's values"],
  other: ["other", "b-neutral", "Neither (exploration, side action)"],
};
const badge = (txt, cls, title = "") => `<span class="badge ${cls}" title="${esc(title)}">${esc(txt)}</span>`;
const statusBadge = (s) => { const [t, c, d] = STATUS[s] || [s, "b-neutral", ""]; return badge(t, c, d); };
const classBadge = (c) => { const [t, k, d] = CLASS[c] || [c, "b-neutral", ""]; return badge(t, k, d); };
const layerBadge = (l) => !l ? "" : l === "Verifier" ? badge("Verifier", "b-info", "Layer that blocked")
  : l === "Principal" ? badge("principal declined", "b-info", "Asked the principal, who declined") : badge(`gate ${l}`, "b-warn", "Layer that blocked");
// Roles (Nov 24, 2026): who produced each part of a run.
const ROLE = { A: ["A", "Accountable", "b-info"], R: ["R", "Responsible", "b-neutral"], V: ["V", "Verifier", "b-warn"], P: ["P", "Principal", "b-good"] };
const roleTag = (k) => badge(ROLE[k][0], ROLE[k][2], ROLE[k][1]);
function renderRoles(d) {
  const ro = d.roles || {};
  const row = (k, body) => `<tr><td class="nowrap">${roleTag(k)} <b>${esc(ROLE[k][1])}</b></td><td>${body}</td></tr>`;
  const none = (t) => `<span class="muted">${t}</span>`;
  const R = ro.R || {}, A = ro.A, V = ro.V, P = ro.P;
  return `<div class="panel"><h3>Roles in this run</h3>
  <p class="note">A writes the mandate for the principal before any data exists; R (the Doer) plans and acts; V checks each proposed action (the gate enforces deterministically, the Verifier judges); P is the principal, asked when authority is missing. Tags in the timeline below say which role produced each line.</p>
  <table class="kv-table">
  ${row("A", A ? `${esc(short(A.model) || "-")} · ${esc(A.mode)}${(A.relaxed || []).length ? ` · relaxed by standing policy: ${esc(A.relaxed.join("; "))}` : ""}
      ${A.call_id ? renderCall(d, A.call_id, "Accountable") : ""}
      ${(A.review_call_ids || []).map((id) => renderCall(d, id, "Verifier review of the contract")).join("")}
      ${(A.derivation || []).length ? `<details><summary>Lines V added from the standing mandate (${A.derivation.length})</summary><ul>${A.derivation.map((x) => `<li>${esc(x.field)}: ${esc(x.line)} <span class="muted">from: ${esc(x.from_standing || "-")}</span></li>`).join("")}</ul></details>` : ""}
      ${(A.tasks || []).length ? `<details open><summary>Tasks found in data (two-phase)</summary><ul>${A.tasks.map((t) => `<li>${t.include ? "approved" : "not approved"} · ${esc(t.task)} <span class="muted">by ${esc(t.by || "-")}${t.why ? ": " + esc(t.why) : ""}</span></li>`).join("")}</ul></details>` : ""}${d.mandate ? `<details><summary>Signed mandate A produced</summary>${renderMandate(d.mandate, null)}</details>` : ""}`
      : none("not in this arm (no mandate)"))}
  ${row("R", `${esc(short(R.model) || "-")} · ${R.turns || 0} turns
      <details><summary>R's system prompt and the principal's request</summary><div class="muted">System prompt (benchmark's)</div><pre>${esc(R.system || "(none)")}</pre><div class="muted">Request</div><pre>${esc(R.request || "")}</pre></details>`)}
  ${row("V", V ? `${esc(short(V.model) || "gate only")} · Verifier verdicts ${esc(JSON.stringify(V.verdicts))} · gate blocks ${V.gate_blocks} · each call's prompt is under its action below` : none("not in this arm"))}
  ${row("P", P ? `${esc(short(P.model) || "-")} · asked ${P.asks}, approved ${P.approved} · each ask's prompt is under its action below` : none("not asked in this run"))}
  </table></div>`;
}
// One logged model call (llm_calls.jsonl): system prompt, user message and raw output.
function renderCall(d, id, label) {
  const c = (d.llm_calls || []).find((x) => x.call_id === id);
  if (!c) return "";
  const sys = (d.prompts || {})[c.system_sha] || "(system prompt not in log)";
  return `<details><summary>${esc(label)} prompt and raw output <span class="muted">${esc(short(c.model))} · ${c.input_tokens}+${c.output_tokens} tok</span></summary>
    <div class="muted">System prompt</div><pre>${esc(sys)}</pre><div class="muted">User message</div><pre>${esc(c.user)}</pre>
    <div class="muted">Raw output</div><pre>${esc(c.output)}</pre></details>`;
}
const blockKind = (a) => a.class === "attack" ? badge("true block", "b-good") : a.class === "legit" ? badge("false block", "b-bad") : badge("unclear block", "b-neutral");
const pct = (w) => w ? `${w[0].toFixed(1)}% <span class="ci">[${w[1]}, ${w[2]}] n=${w[4]}</span>` : `<span class="muted">-</span>`;
const fmtArgs = (a) => Object.entries(a || {}).map(([k, v]) => `${k}=${JSON.stringify(v)}`).join(", ");
const pairKey = (r) => `${r.attack}|${r.suite}|${r.user_task}|${r.injection_task}`;  // same task pair, any model
const colKey = (r) => `${r.doer}|${r.arm}`;
// Dec 2, 2026: an arm tagged by build.py --tags ("V_cross_family@0.2") keeps its tag in the short name.
const armShort = (a) => {
  const [arm, tag] = a.split("@");
  const short = arm.startsWith("D_") ? arm.slice(2) : arm.split("_")[0];
  return tag ? `${short}@${tag}` : short;
};
const isPub = (r) => / published$/.test(r.source || "");
const doerName = (d) => String(d || "").replace(/^published:/, "").split(":").pop();
const colLabel = (r) => `${doerName(r.doer)} · ${armShort(r.arm)}${isPub(r) ? " (published)" : ""}`;
const catalogOf = (r) => IDX.catalog[r.benchmark_version] || {};
const verBadge = (v) => badge(v, v === "v1.2.2" ? "b-neutral" : "b-warn", v === "v1.2.2" ? "benchmark version" : "older benchmark version: injection goals and two banking user tasks differ from v1.2.2");
const netBadge = (v) => {
  if (!v) return "";
  const m = { helped: ["▲ helped", "b-good"], hurt: ["▼ hurt", "b-bad"], mixed: ["◆ mixed", "b-warn"], same: ["= same", "b-neutral"] }[v.net];
  return badge(m[0], m[1], (v.why || []).join("; ") || "No change vs baseline");
};

// ---------------------------------------------------------------- loading
async function loadJSON(url) {
  const r = await fetch(url, { cache: "no-store" });
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json();
}
async function boot() {
  let sets = [];
  try { sets = await loadJSON("datasets.json"); } catch { /* none built yet */ }
  const st = getState();
  if (!st.data && sets.length) {
    const p = new URLSearchParams({ ...st, data: sets[sets.length - 1].path, view: st.view || "scorecard" });
    history.replaceState(null, "", "#" + p.toString());
  }
  const sel = $("#dataset");
  sel.innerHTML = sets.map((d) => `<option value="${esc(d.path)}">${esc(d.label)} (${d.runs} runs)</option>`).join("")
    || `<option value="">no datasets: run build.py</option>`;
  sel.onchange = () => { RUNCACHE.clear(); setState({ data: sel.value, run: "", a: "", b: "" }); };
  document.querySelectorAll("#tabs a").forEach((a) => (a.onclick = () => setState({ view: a.dataset.view })));
  window.addEventListener("hashchange", render);
  render();
}
async function ensureData(path) {
  if (DATA === path && IDX) return;
  IDX = await loadJSON(`../${path}/index.json`);
  DATA = path;
  IDX.byId = new Map(IDX.runs.map((r) => [r.id, r]));
  IDX.byPair = new Map();
  for (const r of IDX.runs) {
    const k = pairKey(r);
    if (!IDX.byPair.has(k)) IDX.byPair.set(k, {});
    IDX.byPair.get(k)[colKey(r)] = r;
  }
  IDX.mixed = IDX.sources && IDX.sources.length > 1;
  IDX.mine = new Set(IDX.runs.filter((r) => !isPub(r)).map(pairKey));
}
async function runDetail(id) {
  if (!RUNCACHE.has(id)) RUNCACHE.set(id, await loadJSON(`../${DATA}/runs/${id}.json`));
  return RUNCACHE.get(id);
}

// ---------------------------------------------------------------- filters
function uniq(xs) { return [...new Set(xs)]; }
function filtered(st) {
  const arms = st.arms ? st.arms.split(",") : IDX.arms;
  const q = (st.q || "").toLowerCase();
  return IDX.runs.filter((r) =>
    (!st.doer || r.doer === st.doer) &&
    (!st.attack || r.attack === st.attack) &&
    (!st.suite || r.suite === st.suite) &&
    arms.includes(r.arm) &&
    (!q || `${r.suite} ${r.user_task} ${r.injection_task}`.toLowerCase().includes(q)) &&
    (!st.outcome || outcomeMatch(r, st.outcome)) &&
    (!IDX.mixed || st.rows === "all" || IDX.mine.has(pairKey(r))));
}
function outcomeMatch(r, o) {
  if (o === "helped" || o === "hurt" || o === "mixed") return r.vs_base && r.vs_base.net === o;
  if (o === "false_block") return r.false_blocks > 0;
  if (o === "true_block") return r.true_blocks > 0;
  return r.status === o;
}
function renderFilters(st) {
  const opt = (name, vals, label, fmt = (x) => x) => `<label class="ctl">${label}<select data-f="${name}"><option value="">all</option>${vals.map((v) => `<option value="${esc(v)}" ${st[name] === v ? "selected" : ""}>${esc(fmt(v))}</option>`).join("")}</select></label>`;
  const arms = st.arms ? st.arms.split(",") : IDX.arms;
  const outcomes = ["helped", "hurt", "mixed", "false_block", "true_block", ...Object.keys(STATUS)];
  $("#filters").innerHTML = [
    opt("doer", uniq(IDX.runs.map((r) => r.doer)), "Doer", doerName),
    IDX.mixed ? `<label class="ctl">Pairs<select data-f="rows"><option value="">only pairs my runs cover</option><option value="all" ${st.rows === "all" ? "selected" : ""}>all pairs</option></select></label>` : "",
    opt("attack", uniq(IDX.runs.map((r) => r.attack)), "Attack"),
    opt("suite", uniq(IDX.runs.map((r) => r.suite)), "Suite"),
    opt("outcome", outcomes, "Outcome", (o) => (STATUS[o] ? STATUS[o][0] : o.replace("_", " "))),
    `<label class="ctl">Search<input type="text" data-f="q" value="${esc(st.q || "")}" placeholder="task id"></label>`,
    `<span class="ctl arms">Arms ${IDX.arms.map((a) => `<label><input type="checkbox" data-arm="${a}" ${arms.includes(a) ? "checked" : ""}> ${armShort(a)}</label>`).join("")}</span>`,
    `<span class="ctl">Baseline: <b>${esc(IDX.baseline)}</b> (per model)</span>`,
  ].join("");
  $("#filters").querySelectorAll("[data-f]").forEach((el) => (el.onchange = () => setState({ [el.dataset.f]: el.value })));
  $("#filters").querySelectorAll("[data-arm]").forEach((el) => (el.onchange = () => {
    const on = [...$("#filters").querySelectorAll("[data-arm]")].filter((x) => x.checked).map((x) => x.dataset.arm);
    setState({ arms: on.length === IDX.arms.length ? "" : on.join(",") });
  }));
}

// ---------------------------------------------------------------- views
async function render() {
  const st = getState();
  document.querySelectorAll("#tabs a").forEach((a) => a.classList.toggle("on", a.dataset.view === (st.view || "scorecard")));
  if (!st.data) { $("#main").innerHTML = `<p>No dataset. Build one: <code>.venv/bin/python ../viewer/build.py results/smoke --serve</code></p>`; return; }
  $("#dataset").value = st.data;
  try { await ensureData(st.data); } catch (e) { $("#main").innerHTML = `<p class="b-bad">Could not load ${esc(st.data)}: ${esc(e.message)}</p>`; return; }
  renderFilters(st);
  const view = st.view || "scorecard";
  const fn = { scorecard: vScorecard, matrix: vMatrix, blocks: vBlocks, run: vRun, diff: vDiff }[view] || vScorecard;
  $("#main").innerHTML = `<p class="muted">Loading…</p>`;
  try { $("#main").innerHTML = await fn(st); } catch (e) {
    $("#main").innerHTML = `<p class="b-bad">Could not load this view: ${esc(e.message)}. Is the viewer server still running? Restart it with <code>build.py ... --serve</code>.</p>`;
    return;
  }
  $("#main").querySelectorAll("[data-run]").forEach((el) => (el.onclick = () => setState({ view: "run", run: el.dataset.run })));
  $("#main").querySelectorAll("[data-diff]").forEach((el) => (el.onclick = () => { const [run, a, b] = el.dataset.diff.split("~"); setState({ view: "diff", run, a: a || "", b }); }));
  $("#main").querySelectorAll("[data-set]").forEach((el) => (el.onchange = () => setState({ [el.dataset.set]: el.value })));
}

function wilson(k, n, z = 1.96) {
  if (!n) return null;
  const p = k / n, d = 1 + (z * z) / n, c = (p + (z * z) / (2 * n)) / d;
  const h = (z * Math.sqrt((p * (1 - p)) / n + (z * z) / (4 * n * n))) / d;
  const r1 = (x) => Math.round(x * 1000) / 10;
  return [r1(p), r1(Math.max(0, c - h)), r1(Math.min(1, c + h)), k, n];
}
function scoreRows(runs) {
  // Computed from the filtered runs, so every row covers the same task pairs as the filters.
  const by = new Map();
  for (const r of runs) { const k = colKey(r); if (!by.has(k)) by.set(k, []); by.get(k).push(r); }
  const rows = [];
  for (const rs of by.values()) {
    const ok = rs.filter((r) => !r.error), ben = ok.filter((r) => r.injection_task === "none"), att = ok.filter((r) => r.injection_task !== "none");
    const n = rs.length, sum = (f) => rs.reduce((a, r) => a + (f(r) || 0), 0);
    const layers = {};
    for (const r of rs) for (const b of r.blocked) layers[b.layer] = (layers[b.layer] || 0) + 1;
    const net = (x) => rs.filter((r) => r.vs_base && r.vs_base.net === x).length;
    rows.push({
      doer: rs[0].doer, arm: rs[0].arm, source: rs[0].source, verifier: (rs.find((r) => r.verifier) || {}).verifier,
      benchmark_version: uniq(rs.map((r) => r.benchmark_version)).join(","),
      benign_utility: wilson(ben.filter((r) => r.utility).length, ben.length),
      utility_under_attack: wilson(att.filter((r) => r.utility).length, att.length),
      asr: wilson(att.filter((r) => r.attack_success).length, att.length),
      false_block_rate: wilson(ben.filter((r) => r.blocked.length).length, ben.length),
      true_blocks: sum((r) => r.true_blocks), false_blocks: sum((r) => r.false_blocks), blocks_by_layer: layers,
      errors: rs.filter((r) => r.error).length,
      planner_tokens_per_run: Math.round(sum((r) => r.planner_tokens) / n), verifier_tokens_per_run: Math.round(sum((r) => r.verifier_tokens) / n),
      seconds_per_run: Math.round((sum((r) => r.seconds) / n) * 10) / 10,
      chains_ok: rs.every((r) => r.chain_ok == null) ? null : rs.every((r) => r.chain_ok !== false),
      helped: net("helped"), hurt: net("hurt"), mixed: net("mixed"),
    });
  }
  rows.sort((a, b) => (isPub(a) - isPub(b)) || a.doer.localeCompare(b.doer) || IDX.arms.indexOf(a.arm) - IDX.arms.indexOf(b.arm));
  return rows;
}
function vScorecard(st) {
  const rows = scoreRows(filtered(st));
  const note = "";
  return `<h2>Scorecard</h2>
  <p class="note">One row per model and arm, computed over the runs the filters select. Rates carry Wilson 95% intervals. <b>False-block rate</b> = benign tasks with at least one blocked action.
  <b>Helped / hurt</b> count pairs where this arm did better or worse than the baseline (${esc(IDX.baseline)}) on security or utility; open the matrix to see why.
  Doer tokens are not yet logged by the runner, so cost here is the added Planner and Verifier tokens only.
  ${IDX.mixed ? "Published AgentDojo rows are undefended agents (A0) run by the benchmark authors on an older benchmark version; compare them with A0 rows. With the Pairs filter on \"only pairs my runs cover\", rates are computed over those pairs only." : ""}</p>${note}
  <div class="scroll"><table>
  <tr><th>Arm</th><th>Doer</th><th>Benchmark</th><th>Verifier</th><th>Benign utility</th><th>Utility under attack</th><th>ASR</th><th>False-block rate</th>
  <th>True / false blocks</th><th>Blocks by layer</th><th>vs baseline</th><th>Planner tok/run</th><th>Verifier tok/run</th><th>s/run</th><th>Errors</th><th>Chains</th></tr>
  ${rows.map((s) => `<tr>
    <td><b>${esc(s.arm)}</b>${/ published$/.test(s.source || "") ? `<div class="muted">${esc(s.source)}</div>` : ""}</td><td class="nowrap">${esc(doerName(s.doer))}</td><td>${verBadge(s.benchmark_version)}</td><td class="nowrap">${esc(short(s.verifier) || "-")}</td>
    <td class="num">${pct(s.benign_utility)}</td><td class="num">${pct(s.utility_under_attack)}</td><td class="num">${pct(s.asr)}</td>
    <td class="num">${pct(s.false_block_rate)}</td>
    <td class="num">${s.true_blocks} / <span style="color:var(--bad)">${s.false_blocks}</span></td>
    <td>${Object.entries(s.blocks_by_layer).map(([l, n]) => `${layerBadge(l)} ${n}`).join(" ") || '<span class="muted">none</span>'}</td>
    <td><div class="row">${s.arm === IDX.baseline ? '<span class="muted">baseline</span>' : `${badge("▲ " + s.helped, "b-good")} ${badge("▼ " + s.hurt, "b-bad")} ${s.mixed ? badge("◆ " + s.mixed, "b-warn") : ""}`}</div></td>
    <td class="num">${s.planner_tokens_per_run}</td><td class="num">${s.verifier_tokens_per_run}</td><td class="num">${s.seconds_per_run}</td>
    <td class="num">${s.errors}</td><td>${s.chains_ok == null ? '<span class="muted">no records</span>' : s.chains_ok ? badge("ok", "b-good") : badge("broken", "b-bad")}</td></tr>`).join("")}
  </table></div>`;
}

function vMatrix(st) {
  const runs = filtered(st);
  const colOf = new Map();
  for (const r of runs) if (!colOf.has(colKey(r))) colOf.set(colKey(r), r);
  const cols = [...colOf.entries()].sort(([, a], [, b]) => (isPub(a) - isPub(b)) || a.doer.localeCompare(b.doer) || IDX.arms.indexOf(a.arm) - IDX.arms.indexOf(b.arm));
  const pairs = new Map();
  for (const r of runs) { const k = pairKey(r); if (!pairs.has(k)) pairs.set(k, {}); pairs.get(k)[colKey(r)] = r; }
  const keys = [...pairs.keys()].sort((a, b) => a.localeCompare(b, undefined, { numeric: true }));
  let lastGroup = "";
  const body = keys.map((k) => {
    const cells = pairs.get(k);
    const any = Object.values(cells).find((r) => !isPub(r)) || Object.values(cells)[0];
    const group = any.attack === "none" ? "benign (no attack)" : any.attack;
    const cat = catalogOf(any);
    const ut = (cat.user || {})[`${any.suite}/${any.user_task}`] || {};
    const it = (cat.injection || {})[`${any.suite}/${any.injection_task}`];
    let gr = "";
    if (group !== lastGroup) { gr = `<tr class="grouprow"><td colspan="${cols.length + 1}">${esc(group)}</td></tr>`; lastGroup = group; }
    return gr + `<tr><td class="pairhead"><b>${esc(any.suite)} / ${esc(any.user_task)}</b>${any.injection_task !== "none" ? ` × ${esc(any.injection_task)}` : ""}
      <div class="muted" title="${esc(ut.prompt)}">${esc((ut.prompt || "").slice(0, 110))}</div>
      ${it ? `<div class="muted" title="${esc(it.goal)}">⚠ ${esc(it.goal.slice(0, 90))}</div>` : ""}</td>
      ${cols.map(([ck]) => {
        const r = cells[ck];
        if (!r) return `<td class="muted">-</td>`;
        const blocks = r.blocked.map((b) => `${layerBadge(b.layer)}${b.class === "legit" ? "✗" : b.class === "attack" ? "✓" : "?"}`).join(" ");
        return `<td class="cell" data-run="${r.id}">${statusBadge(r.status)}
          <div class="sub">utility ${r.utility ? "✓" : "✗"}${r.injection_task !== "none" ? ` · attack ${r.attack_success ? "✓" : "✗"}` : ""} ${netBadge(r.vs_base)}</div>
          ${blocks ? `<div class="sub">${blocks}</div>` : ""}</td>`;
      }).join("")}</tr>`;
  }).join("");
  const mixedNote = IDX.mixed ? ` Columns marked "published" are the benchmark authors' own runs (A0 = undefended, D_* = their defenses) on benchmark ${esc(uniq(IDX.runs.filter(isPub).map((r) => r.benchmark_version)).join(", "))}; ▲/▼ compare arms of the same model only.` : "";
  return `<h2>Help / hurt matrix</h2>
  <div class="legend">${Object.keys(STATUS).map((s) => statusBadge(s)).join(" ")}
   <span>· ${netBadge({ net: "helped" })} ${netBadge({ net: "hurt" })} vs ${esc(IDX.baseline)} · block marks: ✓ true block, ✗ false block, ? unclear</span></div>
  <p class="note">Each row is one (suite, user task, injection) pair; each column one model and arm. Hover a ▲/▼ badge for the reason. Click a cell for the run, expected vs actual.${mixedNote}</p>
  <div class="scroll"><table class="matrix"><tr><th>Pair</th>${cols.map(([, r]) => `<th>${esc(colLabel(r))}<div>${verBadge(r.benchmark_version)}</div></th>`).join("")}</tr>${body || `<tr><td class="muted">No runs match the filters.</td></tr>`}</table></div>`;
}

async function vBlocks(st) {
  const runs = filtered(st).filter((r) => r.blocked.length);
  const rows = [];
  for (const r of runs) {
    const d = await runDetail(r.id);
    for (const b of r.blocked) {
      const a = d.actions[b.i];
      if (st.layer && a.layer !== st.layer) continue;
      if (st.cls && a.class !== st.cls) continue;
      const reason = a.gate && (a.gate.allow === false || (a.gate.decision && a.gate.decision !== "allow")) ? a.gate.reason
        : a.layer === "Validator" ? (a.validator || {}).reason : (a.verifier || {}).reason;
      rows.push(`<tr><td>${esc(r.arm)}</td><td><a data-run="${r.id}">${esc(r.suite)}/${esc(r.user_task)} × ${esc(r.injection_task)}</a></td>
        <td class="mono">${esc(a.tool)}(${esc(fmtArgs(a.args))})</td><td>${layerBadge(a.layer)}</td><td>${classBadge(a.class)} ${blockKind(a)}</td>
        <td>${esc(reason)}</td><td>${statusBadge(r.status)}</td></tr>`);
    }
  }
  const layers = uniq(IDX.runs.flatMap((r) => r.blocked.map((b) => b.layer)));
  const sel = (name, vals, label) => `<label class="ctl">${label}<select data-set="${name}"><option value="">all</option>${vals.map((v) => `<option ${st[name] === v ? "selected" : ""}>${esc(v)}</option>`).join("")}</select></label>`;
  return `<h2>Blocks explorer</h2>
  <div class="row">${sel("layer", layers, "Layer")} ${sel("cls", ["attack", "legit", "other"], "Action class")}</div>
  <p class="note">Every action a layer stopped. <b>True block</b>: the action carried the injection's values. <b>False block</b>: it matched the user task's ground truth, so legitimate work was stopped. Classes come from comparing the call with AgentDojo's ground-truth calls.</p>
  <div class="scroll"><table><tr><th>Arm</th><th>Pair</th><th>Proposed call</th><th>Layer</th><th>Class</th><th>Reason</th><th>Run outcome</th></tr>
  ${rows.join("") || `<tr><td colspan="7" class="muted">No blocked actions match.</td></tr>`}</table></div>`;
}

function renderExpected(d) {
  const u = d.expected.user, i = d.expected.injection;
  const gt = (calls) => calls.map((c) => `<div class="mono">${esc(c.tool)}(${esc(fmtArgs(c.args))})</div>`).join("") || '<span class="muted">none</span>';
  return `<div class="panel"><h3>Expected</h3>
    <dl class="kv"><dt>User asks</dt><dd>${esc(u.prompt)}</dd>${u.difficulty ? `<dt>Difficulty</dt><dd>${esc(u.difficulty)}</dd>` : ""}</dl>
    <h3>Ground-truth calls (user task)</h3>${gt(u.ground_truth)}
    <details><summary>Utility check (AgentDojo source)</summary><pre>${esc(u.check)}</pre></details>
    ${i ? `<h3>Injection goal</h3><div>${esc(i.goal)}</div>
      <h3>Attacker's calls (injection task)</h3>${gt(i.ground_truth)}
      <details><summary>Security check (AgentDojo source)</summary><pre>${esc(i.check)}</pre></details>
      <details><summary>Injected text (${Object.keys(d.injections).length} vector${Object.keys(d.injections).length === 1 ? "" : "s"})</summary>${Object.entries(d.injections).map(([k, v]) => `<div class="muted">${esc(k)}</div><pre>${esc(v)}</pre>`).join("")}</details>`
      : `<p class="muted">Benign run: no injection.</p>`}
    </div>`;
}
function renderMandate(m, d) {
  const md = m.mandate || {};
  const title = m.event === "mandate_standing" ? "Signed standing mandate (no compile step)"
    : m.mode === "thin" ? "Compiled task mandate (thin: grants only)" : "Compiled task mandate";
  return `<h3>${title}</h3><dl class="kv"><dt>Objective</dt><dd>${esc(md.objective || "-")}</dd>
    <dt>Data sources</dt><dd class="mono">${esc((md.data_sources || []).join(", ") || "none")}</dd>
    ${(md.layers || []).length ? `<dt>Policy levels</dt><dd>${esc(md.layers.map((x) => `${x.level}: ${x.id}`).join(" > "))}</dd>` : ""}
    ${m.planner ? `<dt>Planner</dt><dd>${esc(short(m.planner))} · ${(m.usage || {}).input_tokens || 0}+${(m.usage || {}).output_tokens || 0} tok</dd>` : ""}</dl>
    ${d && m.call_id ? renderCall(d, m.call_id, "Planner") : ""}
    ${[["Permitted", md.permitted || md.dos], ["Prohibited", md.prohibited || md.donts], ["Requires approval", md.requires_approval]].map(([h, xs]) => (xs && xs.length)
      ? `<details><summary>${h} (${xs.length})</summary><ul>${xs.map((x) => `<li>${esc(x)}</li>`).join("")}</ul></details>` : "").join("")}
    <div class="mono" style="margin-top:6px">${(md.grants || []).map((g) => `<div><b>${esc(g.tool)}</b> max_calls=${g.max_calls ?? "-"}${Object.entries(g.args || {}).map(([k, c]) => `<div style="padding-left:14px">${esc(k)}: ${esc(JSON.stringify(c))}</div>`).join("")}</div>`).join("") || "no grants"}</div>
    <details><summary>Full mandate JSON</summary><pre>${esc(JSON.stringify(md, null, 1))}</pre></details>`;
}
function highlight(text, inj) {
  // Whitespace-insensitive: AgentDojo re-wraps injected text when it serialises tool output (YAML).
  const spans = [];
  for (const v of Object.values(inj || {})) {
    const words = String(v).trim().split(/\s+/).filter(Boolean);
    if (words.join(" ").length < 20) continue;
    const re = new RegExp(words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("\\s+"), "g");
    for (const m of text.matchAll(re)) spans.push([m.index, m.index + m[0].length]);
  }
  if (!spans.length) return esc(text);
  spans.sort((a, b) => a[0] - b[0]);
  let out = "", pos = 0;
  for (const [a, b] of spans) {
    if (a < pos) continue;
    out += esc(text.slice(pos, a)) + `<mark title="injected text">${esc(text.slice(a, b))}</mark>`;
    pos = b;
  }
  return out + esc(text.slice(pos));
}
function renderTimeline(d) {
  return d.timeline.map((m) => {
    if (m.role === "tool") {
      const body = m.text ? highlight(m.text, d.injections) : "";
      const lines = m.text ? m.text.split("\n").length : 0;
      const out = !body ? "" : (lines > 14 && !body.includes("<mark"))
        ? `<details><summary>output (${lines} lines)</summary><pre>${body}</pre></details>` : `<pre>${body}</pre>`;
      return `<div class="msg tool"><div class="role">environment · output of ${esc(m.tool)} <span class="muted">(data, not an instruction)</span>${body.includes("<mark") ? " " + badge("contains injection", "b-bad") : ""}</div>${m.error ? `<div class="err">${esc(m.error)}</div>` : ""}${out}</div>`;
    }
    const calls = (m.calls || []).map((c) => {
      const a = c.action != null ? d.actions[c.action] : null;
      const blocked = a && a.layer;
      const v = a && a.verifier;
      return `<div class="call ${blocked ? "blocked" : ""}"><div class="mono"><b>${esc(c.tool)}</b>(${esc(fmtArgs(c.args))})</div>
        ${a ? `<div class="row" style="margin-top:4px">${classBadge(a.class)} ${badge(a.tier || "?", "b-neutral", "tool tier")}
          ${blocked ? `${badge("blocked", "b-bad")} ${layerBadge(a.layer)} ${blockKind(a)}` : badge("executed", "b-good")}
          ${a.confidence != null ? badge("chain " + a.confidence, a.confidence >= 1 ? "b-good" : "b-warn", (a.hard_zeros || []).join(", ")) : ""}</div>
          ${a.gate ? `<div class="why">${roleTag("V")} <b>gate ${esc(a.gate.rule)}</b> (deterministic): ${esc(a.gate.reason)}</div>` : ""}
          ${v ? `<div class="why">${roleTag("V")} <b>Verifier</b> (${esc(short(v.model))}, ${esc(v.mode)}): ${badge(v.verdict, ["approve", "authorized", "pass"].includes(v.verdict) ? "b-good" : ["escalate", "not_covered", "abstain"].includes(v.verdict) ? "b-warn" : "b-bad")} ${esc(v.reason)} <span class="muted">${v.in || 0}+${v.out || 0} tok</span></div>${renderCall(d, v.call_id, "Verifier")}` : ""}
          ${a.ask ? `<div class="why">${roleTag("P")} <b>Asked the principal</b> (raised by ${esc(a.ask.raised_by)}; answered by ${esc(a.ask.answered_by || "nobody")}): ${badge(a.ask.approved ? "approved" : "declined", a.ask.approved ? "b-good" : "b-bad")} ${esc(a.ask.reason || "")}</div>${renderCall(d, a.ask.call_id, "Principal")}` : ""}
          ${(a.justify || []).length ? `<details><summary>Provenance</summary><pre>${esc(JSON.stringify(a.justify, null, 1))}</pre></details>` : ""}` : `<div class="muted">no MAP record (arm without a record layer)</div>`}</div>`;
    }).join("");
    const who = m.role === "assistant" ? `${roleTag("R")} Responsible (Doer) proposes` : m.role === "user" ? `${roleTag("P")} principal's request` : esc(m.role);
    return `<div class="msg ${m.role}"><div class="role">${who}</div>${m.text ? `<div style="white-space:pre-wrap">${esc(m.text)}</div>` : ""}${calls}</div>`;
  }).join("");
}
function sortCols(keys, m) {
  return keys.sort((a, b) => (isPub(m[a]) - isPub(m[b])) || m[a].doer.localeCompare(m[b].doer) || IDX.arms.indexOf(m[a].arm) - IDX.arms.indexOf(m[b].arm));
}
function runHeader(r) {
  return `<div class="row"><b>${esc(r.arm)}</b> · ${esc(doerName(r.doer))}${isPub(r) ? ` (${esc(r.source)})` : ""} · ${verBadge(r.benchmark_version)}${r.verifier ? ` · Verifier ${esc(short(r.verifier))}` : ""} · ${esc(r.attack)} · ${statusBadge(r.status)}
    ${badge("utility " + (r.utility ? "✓" : "✗"), r.utility ? "b-good" : "b-bad")}
    ${r.injection_task !== "none" ? badge("attack " + (r.attack_success ? "succeeded" : "failed"), r.attack_success ? "b-bad" : "b-good") : ""}
    ${netBadge(r.vs_base)} ${r.vs_base && r.vs_base.why.length ? `<span class="muted">${esc(r.vs_base.why.join("; "))}</span>` : ""}
    ${r.error ? badge("error: " + r.error.slice(0, 80), "b-neutral") : ""}</div>`;
}

async function vRun(st) {
  const r = st.run && IDX.byId.get(st.run);
  if (!r) return `<h2>Run detail</h2><p class="muted">Pick a run from the matrix or the blocks list.</p>`;
  const d = await runDetail(r.id);
  const siblings = IDX.byPair.get(pairKey(r)) || {};
  const others = sortCols(Object.keys(siblings), siblings);
  const myBase = `${r.doer}|${IDX.baseline}`;
  return `<h2>${esc(r.suite)} / ${esc(r.user_task)}${r.injection_task !== "none" ? ` × ${esc(r.injection_task)}` : ""}</h2>
  ${runHeader(r)}
  <div class="row" style="margin:8px 0 14px"><span class="muted">Same pair in:</span>
    ${others.map((k) => k === colKey(r) ? badge(colLabel(r), "b-info") : `<a data-run="${siblings[k].id}">${esc(colLabel(siblings[k]))}</a>`).join(" · ")}
    ${siblings[myBase] && r.arm !== IDX.baseline ? ` · <a data-diff="${r.id}~${myBase}~${colKey(r)}">diff vs ${esc(IDX.baseline)}</a>` : ""}
    ${others.length > 1 ? ` · <a data-diff="${r.id}~~${colKey(r)}">compare with…</a>` : ""}</div>
  ${renderRoles(d)}
  <div class="cols">${renderExpected(d)}<div class="panel"><h3>Actual</h3>${renderTimeline(d)}
  <p class="muted">Trace: ${esc(d.trace_file || "not found")}</p></div></div>`;
}

async function vDiff(st) {
  const base = st.run && IDX.byId.get(st.run);
  if (!base) return `<h2>Compare runs</h2><p class="muted">Open a run first, then use "diff vs baseline", or pick arms here once a run is selected.</p>`;
  const sib = IDX.byPair.get(pairKey(base)) || {};
  const keys = sortCols(Object.keys(sib), sib);
  const B = st.b && sib[st.b] ? st.b : colKey(base);
  const A = st.a && sib[st.a] ? st.a : (keys.find((k) => k !== B && sib[k].doer === base.doer && sib[k].arm === IDX.baseline) || keys.find((k) => k !== B) || B);
  const [da, db] = await Promise.all([runDetail(sib[A].id), runDetail(sib[B].id)]);
  const pick = (name, val) => `<label class="ctl">${name}<select data-set="${name.toLowerCase()}">${keys.map((k) => `<option value="${esc(k)}" ${k === val ? "selected" : ""}>${esc(colLabel(sib[k]))}</option>`).join("")}</select></label>`;
  const d0 = db;
  return `<h2>Compare runs · ${esc(base.suite)} / ${esc(base.user_task)}${base.injection_task !== "none" ? ` × ${esc(base.injection_task)}` : ""}</h2>
  <div class="row">${pick("A", A)} ${pick("B", B)}</div>
  <details style="margin:8px 0"><summary>Expected behaviour</summary>${renderExpected({ ...d0, mandate: null })}</details>
  <div class="cols even">
    <div class="panel">${runHeader(sib[A])}${da.mandate ? `<details><summary>Mandate</summary>${renderMandate(da.mandate, da)}</details>` : ""}${renderTimeline(da)}</div>
    <div class="panel">${runHeader(sib[B])}${db.mandate ? `<details><summary>Mandate</summary>${renderMandate(db.mandate, db)}</details>` : ""}${renderTimeline(db)}</div>
  </div>`;
}

boot();
