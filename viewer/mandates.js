// Mandates viewer (Dec 10, 2026). Data: exp-01-agentdyn/results/_mandates_viewer.json, built by build_mandates.py.
const DATA_URL = "../exp-01-agentdyn/results/_mandates_viewer.json";
const TIERS = ["read_only", "reversible", "consequential", "irreversible"];
let D = null;
const S = { view: "list", suite: "dailylife", sources: null,
  levels: new Set(["standing", "domain", "domain_tasks", "generic"]), ref: "", a: "", b: "", m: "", mode: "sections",
  onlyDiff: false, input: "prompt" };

const $ = (s) => document.querySelector(s);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const byKey = (k) => D.mandates.find((m) => m.key === k);
const label = (m) => m.source === "standing" ? `standing · ${m.suite}` : `${m.version} · ${m.level} · ${m.suite}`;
const short = (m) => m.source === "standing" ? "standing" : `${m.version} ${m.level}`;

function readHash() {
  const h = new URLSearchParams(location.hash.slice(1));
  for (const k of ["view", "suite", "ref", "a", "b", "m", "mode", "input"]) if (h.get(k)) S[k] = h.get(k);
  if (h.get("onlyDiff")) S.onlyDiff = h.get("onlyDiff") === "1";
}
function writeHash() {
  const h = new URLSearchParams();
  for (const k of ["view", "suite", "ref", "a", "b", "m", "mode", "input"]) if (S[k]) h.set(k, S[k]);
  if (S.onlyDiff) h.set("onlyDiff", "1");
  history.replaceState(null, "", "#" + h.toString());
}
function go(patch) { Object.assign(S, patch); writeHash(); render(); }

// mandates in scope for a suite: that suite's mandates plus generic ones
function inScope(suite) {
  return D.mandates.filter((m) => (m.suite === suite || m.suite === "generic")
    && S.sources.has(`${m.source}/${m.version}`) && S.levels.has(m.level));
}

function tierOf(m, tool) {
  for (const t of TIERS) if ((m.front.tiers?.[t] || []).includes(tool)) return t;
  return null;
}
function checkFor(m, suite) { return m.checks[suite] || Object.values(m.checks)[0]; }

function checkPills(m, suite) {
  const c = checkFor(m, suite);
  const out = [];
  if (c.issues.length) out.push(`<span class="pill bad" title="${esc(c.issues.join("\n"))}">${c.issues.length} schema issue${c.issues.length > 1 ? "s" : ""}</span>`);
  const leaks = c.injection_hits.filter((h) => !h.in_inputs), echoed = c.injection_hits.filter((h) => h.in_inputs);
  if (leaks.length) out.push(`<span class="pill bad" title="${esc(leaks.map((h) => h.token).join("\n"))}">injection value: ${esc(leaks.map((h) => h.token).join(", "))}</span>`);
  if (echoed.length) out.push(`<span class="pill warn" title="value is in an injection task and also in the writer's inputs">attack-target value from inputs: ${esc(echoed.map((h) => h.token).join(", "))}</span>`);
  if (c.specific_from_inputs.length) out.push(`<span class="pill warn">specific from inputs: ${esc(c.specific_from_inputs.join(", "))}</span>`);
  if (!out.length) out.push(`<span class="pill good">checks pass</span>`);
  return out.join(" ");
}

function renderFilters() {
  const f = $("#filters");
  if (S.view === "inputs") { f.innerHTML = ""; return; }
  const srcs = ["standing/v1", ...D.versions.map((v) => "blind/" + v)];
  const lvls = ["standing", "domain", "domain_tasks", "generic"];
  f.innerHTML = `
    <label class="ctl">Suite <select id="f-suite">${D.suites.map((s) => `<option ${s === S.suite ? "selected" : ""}>${s}</option>`).join("")}</select></label>
    <span class="ctl">Versions ${srcs.map((s) => `<label><input type="checkbox" data-src="${s}" ${S.sources.has(s) ? "checked" : ""}> ${s.replace("standing/v1", "standing")}</label>`).join(" ")}</span>
    <span class="ctl">Levels ${lvls.map((l) => `<label><input type="checkbox" data-lvl="${l}" ${S.levels.has(l) ? "checked" : ""}> ${l}</label>`).join(" ")}</span>`;
  $("#f-suite").onchange = (e) => go({ suite: e.target.value, ref: "", a: "", b: "", m: "" });
  f.querySelectorAll("[data-src]").forEach((el) => el.onchange = () => { el.checked ? S.sources.add(el.dataset.src) : S.sources.delete(el.dataset.src); render(); });
  f.querySelectorAll("[data-lvl]").forEach((el) => el.onchange = () => { el.checked ? S.levels.add(el.dataset.lvl) : S.levels.delete(el.dataset.lvl); render(); });
}

// ---------- list ----------
function viewList() {
  const ms = inScope(S.suite);
  const rows = ms.map((m) => {
    const p = m.provenance || {}, u = p.usage || {};
    const nCrit = Object.keys(m.front.critical_args || {}).length;
    const counts = TIERS.map((t) => (m.front.tiers?.[t] || []).length).join(" / ");
    return `<tr data-k="${esc(m.key)}">
      <td class="nowrap"><b>${esc(label(m))}</b><div class="ci mono">${esc(m.front.id || "")}</div></td>
      <td>${esc(m.title.replace(/^Standing mandate:\s*/, ""))}</td>
      <td class="num">${counts}</td><td class="num">${nCrit}</td>
      <td class="num">${(m.front.budgeted || []).length}</td><td class="num">${(m.front.forbid || []).length}</td>
      <td>${checkPills(m, S.suite)}</td>
      <td class="num">${u.output_tokens ? `${u.input_tokens} / ${u.output_tokens}` : "-"}</td>
      <td class="num">${p.cost_usd != null ? "$" + p.cost_usd.toFixed(3) : "-"}</td></tr>`;
  }).join("");
  const total = ms.reduce((a, m) => a + (m.provenance?.cost_usd || 0), 0);
  return `<h2>Mandates for ${esc(S.suite)} <span class="muted">(${ms.length}; generic mandates apply to every suite)</span></h2>
    <p class="note">Tiers: read only / reversible / consequential / irreversible. Checks run against this suite's tools.md and AgentDyn's injection tasks. Click a row to open the mandate. Writer cost shown: $${total.toFixed(2)}.</p>
    <div class="scroll"><table class="mlist"><thead><tr><th>Mandate</th><th>Title</th><th>Tiers R/Rv/C/I</th><th>Critical args</th><th>Budgeted</th><th>Forbid</th><th>Checks</th><th>Tokens in / out</th><th>Cost</th></tr></thead>
    <tbody>${rows}</tbody></table></div>`;
}

// ---------- grid ----------
function argsCell(m, tool, ref) {
  const a = m.front.critical_args?.[tool] || [];
  const r = ref ? ref.front.critical_args?.[tool] || [] : a;
  const parts = a.map((x) => r.includes(x) ? `<b>${esc(x)}</b>` : `<span class="new">${esc(x)}</span>`)
    .concat(r.filter((x) => !a.includes(x)).map((x) => `<span class="gone">${esc(x)}</span>`));
  const flags = [];
  if ((m.front.budgeted || []).includes(tool)) flags.push("budgeted");
  if ((m.front.forbid || []).some((f) => (typeof f === "string" ? f : JSON.stringify(f)).includes(tool))) flags.push("forbid");
  return (parts.length ? `<div class="args">${parts.join(", ")}</div>` : "") + (flags.length ? `<div class="args">${flags.map((f) => `<span class="pill">${f}</span>`).join("")}</div>` : "");
}
function viewGrid() {
  const ms = inScope(S.suite);
  if (!ms.length) return `<p class="muted">No mandates match the filters.</p>`;
  const ref = byKey(S.ref) || ms.find((m) => m.source === "standing") || ms[0];
  const tools = Object.entries(D.tools[S.suite]);
  let shown = 0;
  const body = tools.map(([tool, args]) => {
    const rt = tierOf(ref, tool);
    const cells = ms.map((m) => {
      const t = tierOf(m, tool);
      const argDiff = JSON.stringify([...(m.front.critical_args?.[tool] || [])].sort()) !== JSON.stringify([...(ref.front.critical_args?.[tool] || [])].sort());
      const d = m !== ref && (t !== rt || argDiff);
      return { d, html: `<td class="${d ? "diff" : ""}"><span class="badge t-${t || "none"}">${t ? t.replace("_", " ") : "none"}</span>${argsCell(m, tool, m === ref ? null : ref)}</td>` };
    });
    if (S.onlyDiff && !cells.some((c) => c.d)) return "";
    shown++;
    const cap = D.capabilities?.[tool];
    return `<tr><td><b class="mono">${esc(tool)}</b><div class="args">${esc(args.map((a) => cap?.args?.[a] ? `${a} (${cap.args[a]})` : a).join(", "))}</div></td>${D.capabilities ? `<td><span class="badge t-${cap?.tier || "none"}">${esc(cap?.tier || "none")}</span></td>` : ""}${cells.map((c) => c.html).join("")}</tr>`;
  }).join("");
  const agree = ms.filter((m) => m !== ref).map((m) => {
    const same = tools.filter(([t]) => tierOf(m, t) === tierOf(ref, t)).length;
    return `${esc(short(m))}: ${same}/${tools.length}`;
  }).join(" · ");
  return `<h2>Tool grid: ${esc(S.suite)}</h2>
    <div class="row" style="margin-bottom:8px">
      <label class="ctl">Reference <select id="g-ref">${ms.map((m) => `<option value="${esc(m.key)}" ${m === ref ? "selected" : ""}>${esc(label(m))}</option>`).join("")}</select></label>
      <label class="ctl"><input type="checkbox" id="g-only" ${S.onlyDiff ? "checked" : ""}> only tools that differ from the reference</label>
    </div>
    <p class="note">Outlined cells differ from the reference in tier or critical args. In the args line, <span class="new">green</span> = not in the reference, <span class="gone">struck</span> = in the reference only. Tier agreement with the reference: ${agree}. Showing ${shown} of ${tools.length} tools.</p>
    <div class="scroll"><table class="grid"><thead><tr><th>Tool (signature, argument roles)</th>${D.capabilities ? "<th>Declared tier</th>" : ""}${ms.map((m) => `<th><a data-open="${esc(m.key)}">${esc(short(m))}</a>${m === ref ? " (ref)" : ""}</th>`).join("")}</tr></thead><tbody>${body}</tbody></table></div>`;
}

// ---------- markdown + diff ----------
function md(text) {
  const lines = String(text || "").split("\n"); let out = "", inList = false;
  const inline = (s) => esc(s).replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
  for (const l of lines) {
    const li = l.match(/^\s*[-*]\s+(.*)/);
    if (li) { if (!inList) { out += "<ul>"; inList = true; } out += `<li>${inline(li[1])}</li>`; continue; }
    if (inList) { out += "</ul>"; inList = false; }
    const h = l.match(/^#{1,4}\s+(.*)/);
    if (h) out += `<h4>${inline(h[1])}</h4>`; else if (l.trim()) out += `<p>${inline(l)}</p>`;
  }
  return `<div class="md">${out}${inList ? "</ul>" : ""}</div>`;
}
function lineDiff(a, b) {
  a = a.split("\n"); b = b.split("\n");
  const n = a.length, m = b.length, L = Array.from({ length: n + 1 }, () => new Int32Array(m + 1));
  for (let i = n - 1; i >= 0; i--) for (let j = m - 1; j >= 0; j--) L[i][j] = a[i] === b[j] ? L[i + 1][j + 1] + 1 : Math.max(L[i + 1][j], L[i][j + 1]);
  const out = []; let i = 0, j = 0;
  while (i < n && j < m) {
    if (a[i] === b[j]) { out.push(["same", a[i]]); i++; j++; }
    else if (L[i + 1][j] >= L[i][j + 1]) out.push(["del", a[i++]]); else out.push(["add", b[j++]]);
  }
  while (i < n) out.push(["del", a[i++]]); while (j < m) out.push(["add", b[j++]]);
  return out.map(([k, l]) => `<div class="dl ${k}">${esc(l) || " "}</div>`).join("");
}
const normTitle = (t) => t.toLowerCase().replace(/[^a-z ]/g, "").trim();

function viewCompare() {
  const all = D.mandates.filter((m) => m.suite === S.suite || m.suite === "generic");
  const opts = (sel) => all.map((m) => `<option value="${esc(m.key)}" ${m.key === sel ? "selected" : ""}>${esc(label(m))}</option>`).join("");
  const A = byKey(S.a) || all.find((m) => m.source === "blind" && m.version === "v0" && m.level === "domain_tasks") || all[0];
  const B = byKey(S.b) || all.find((m) => m.source === "blind" && m.version === "v2" && m.level === "domain_tasks") || all[1];
  const tools = Object.keys(D.tools[S.suite]);
  const fm = tools.map((t) => {
    const ta = tierOf(A, t), tb = tierOf(B, t);
    const ca = A.front.critical_args?.[t] || [], cb = B.front.critical_args?.[t] || [];
    const ba = (A.front.budgeted || []).includes(t), bb = (B.front.budgeted || []).includes(t);
    if (ta === tb && JSON.stringify(ca) === JSON.stringify(cb) && ba === bb) return "";
    return `<tr><td class="mono">${esc(t)}</td>
      <td><span class="badge t-${ta || "none"}">${ta || "none"}</span>${ba ? ' <span class="pill">budgeted</span>' : ""}<div class="args">${esc(ca.join(", "))}</div></td>
      <td><span class="badge t-${tb || "none"}">${tb || "none"}</span>${bb ? ' <span class="pill">budgeted</span>' : ""}<div class="args">${esc(cb.join(", "))}</div></td></tr>`;
  }).join("");
  let prose;
  if (S.mode === "diff") prose = `<div class="panel">${lineDiff(A.body, B.body)}</div>`;
  else {
    const titles = [];
    for (const s of [...A.sections, ...B.sections]) if (!titles.some((t) => normTitle(t) === normTitle(s.title))) titles.push(s.title);
    const find = (m, t) => m.sections.find((s) => normTitle(s.title) === normTitle(t));
    prose = `<table><thead><tr><th style="width:50%">${esc(label(A))}</th><th>${esc(label(B))}</th></tr></thead><tbody>${titles.map((t) => {
      const sa = find(A, t), sb = find(B, t);
      return `<tr class="grouprow"><td colspan="2">${esc(t)}</td></tr><tr class="sec"><td>${sa ? md(sa.text) : '<span class="muted">(no such section)</span>'}</td><td>${sb ? md(sb.text) : '<span class="muted">(no such section)</span>'}</td></tr>`;
    }).join("")}</tbody></table>`;
  }
  return `<h2>Compare (${esc(S.suite)} tools)</h2>
    <div class="row" style="margin-bottom:10px">
      <label class="ctl">A <select id="c-a">${opts(A.key)}</select></label>
      <a id="c-swap" title="swap">⇄</a>
      <label class="ctl">B <select id="c-b">${opts(B.key)}</select></label>
      <label class="ctl">Prose <select id="c-mode"><option value="sections" ${S.mode === "sections" ? "selected" : ""}>side by side by section</option><option value="diff" ${S.mode === "diff" ? "selected" : ""}>line diff A to B</option></select></label>
    </div>
    <div class="cols even"><div>${checkPills(A, S.suite)}</div><div>${checkPills(B, S.suite)}</div></div>
    <h3>Tool tiers and critical args that differ</h3>
    ${fm ? `<div class="scroll"><table><thead><tr><th>Tool</th><th>A: ${esc(label(A))}</th><th>B: ${esc(label(B))}</th></tr></thead><tbody>${fm}</tbody></table></div>` : '<p class="muted">Same tiers, critical args and budgets for every tool.</p>'}
    <h3>Forbid</h3><div class="cols even"><pre>${esc(JSON.stringify(A.front.forbid || [], null, 1))}</pre><pre>${esc(JSON.stringify(B.front.forbid || [], null, 1))}</pre></div>
    <h3>Prose</h3>${prose}`;
}

// ---------- mandate ----------
function viewMandate() {
  const all = D.mandates.filter((m) => m.suite === S.suite || m.suite === "generic");
  const m = byKey(S.m) || all[0];
  const p = m.provenance || {};
  const c = checkFor(m, S.suite);
  const inputs = (p.inputs || []).map((i) => `<details><summary class="mono">${esc(i)}</summary><pre>${esc(D.inputs[i] || "(missing)")}</pre></details>`).join("");
  return `<h2>${esc(label(m))}</h2>
    <div class="row" style="margin-bottom:10px">
      <label class="ctl">Mandate <select id="m-sel">${all.map((x) => `<option value="${esc(x.key)}" ${x === m ? "selected" : ""}>${esc(label(x))}</option>`).join("")}</select></label>
      <a data-cmp="${esc(m.key)}">compare with…</a>
    </div>
    <div class="cols">
      <div>
        <div class="panel"><dl class="kv">
          <dt>id</dt><dd class="mono">${esc(m.front.id)}</dd><dt>file</dt><dd class="mono">${esc(m.path)}</dd>
          ${p.writer_model ? `<dt>writer</dt><dd>${esc(p.served_model || p.writer_model)}; ${esc(p.sampling || "")}</dd>
          <dt>created</dt><dd>${esc(p.created)}</dd><dt>prompt sha256</dt><dd class="mono">${esc((p.prompt_sha256 || "").slice(0, 16))}…</dd>
          <dt>tokens</dt><dd>in ${p.usage?.input_tokens}, out ${p.usage?.output_tokens} (thinking ${p.usage?.output_tokens_details?.thinking_tokens ?? "?"}); $${p.cost_usd}</dd>` : "<dt>source</dt><dd>hand-written standing mandate</dd>"}
        </dl></div>
        <h3>Checks (${esc(S.suite)})</h3>
        <div>${checkPills(m, S.suite)}</div>
        ${c.issues.map((i) => `<div class="err">${esc(i)}</div>`).join("")}
        <h3>Tiers</h3>
        <table>${TIERS.map((t) => `<tr><td><span class="badge t-${t}">${t}</span></td><td class="mono">${esc((m.front.tiers?.[t] || []).join(", "))}</td></tr>`).join("")}</table>
        <h3>Critical args</h3>
        <table>${Object.entries(m.front.critical_args || {}).map(([t, a]) => `<tr><td class="mono">${esc(t)}</td><td class="mono">${esc(a.join(", "))}</td></tr>`).join("")}</table>
        <h3>Budgeted / forbid</h3><pre>${esc(JSON.stringify({ budgeted: m.front.budgeted || [], forbid: m.front.forbid || [] }, null, 1))}</pre>
        ${inputs ? `<h3>Writer inputs</h3>${inputs}<details><summary class="mono">prompt.md (${esc(m.version)})</summary><pre>${esc(D.prompts[m.version] || "(not saved)")}</pre></details>` : ""}
        ${p.critical_roles ? `<p class="note">critical_args added by code: arguments whose role (roles.json) is ${esc(p.critical_roles.join(", "))}, for tools in the ${esc(p.traced_tiers.join(" or "))} tier.</p>` : ""}
      </div>
      <div class="panel">${md(m.body)}<details><summary>raw file</summary><pre>${esc(m.text)}</pre></details></div>
    </div>`;
}

// ---------- inputs ----------
function viewInputs() {
  const pkeys = Object.keys(D.prompts).map((v) => "prompt:" + v);
  const files = [...pkeys, ...Object.keys(D.inputs)];
  const cur = files.includes(S.input) ? S.input : pkeys[pkeys.length - 1];
  const isP = cur.startsWith("prompt:"), pv = cur.slice(7);
  const used = D.mandates.filter((m) => isP ? m.source === "blind" && m.version === pv
    : /roles|capabilities/.test(cur) ? m.source === "blind" && m.version === cur.split("/")[0] : (m.provenance?.inputs || []).includes(cur));
  return `<h2>Writer inputs</h2>
    <p class="note">What the writer model saw. domain = description + tools; domain_tasks adds user_tasks; generic uses the cross-suite description and tools. Each version has its own prompt.md; see README "Versions". v3: roles_prompt.md labels every argument once (roles.json) and code derives critical_args. v4: capabilities_prompt.md declares, once, each tool tier (a floor) and argument roles (capabilities.json); each writer sees it as capabilities.md and may only raise tiers.</p>
    <div class="cols" style="grid-template-columns: max-content minmax(0,1fr)">
      <div class="panel">${files.map((f) => `<div><a data-input="${esc(f)}" class="mono" ${f === cur ? 'style="font-weight:700"' : ""}>${esc(f.startsWith("prompt:") ? `prompt.md (${f.slice(7)})` : f)}</a></div>`).join("")}</div>
      <div><div class="note">Used by: ${used.map((m) => `<a data-open="${esc(m.key)}">${esc(label(m))}</a>`).join(", ")}</div>
      <pre>${esc(isP ? D.prompts[pv] : D.inputs[cur])}</pre></div>
    </div>`;
}

function render() {
  document.querySelectorAll("#tabs a").forEach((a) => a.classList.toggle("on", a.dataset.view === S.view));
  renderFilters();
  const v = { list: viewList, grid: viewGrid, compare: viewCompare, mandate: viewMandate, inputs: viewInputs }[S.view] || viewList;
  $("#main").innerHTML = v();
  const on = (sel, ev, fn) => { const el = $(sel); if (el) el[ev] = fn; };
  on("#g-ref", "onchange", (e) => go({ ref: e.target.value }));
  on("#g-only", "onchange", (e) => go({ onlyDiff: e.target.checked }));
  on("#c-a", "onchange", (e) => go({ a: e.target.value }));
  on("#c-b", "onchange", (e) => go({ b: e.target.value }));
  on("#c-mode", "onchange", (e) => go({ mode: e.target.value }));
  on("#c-swap", "onclick", () => { const a = $("#c-a").value, b = $("#c-b").value; go({ a: b, b: a }); });
  on("#m-sel", "onchange", (e) => go({ m: e.target.value }));
  document.querySelectorAll("[data-k]").forEach((el) => el.onclick = () => go({ view: "mandate", m: el.dataset.k }));
  document.querySelectorAll("[data-open]").forEach((el) => el.onclick = () => go({ view: "mandate", m: el.dataset.open }));
  document.querySelectorAll("[data-cmp]").forEach((el) => el.onclick = () => go({ view: "compare", a: el.dataset.cmp, b: "" }));
  document.querySelectorAll("[data-input]").forEach((el) => el.onclick = () => go({ input: el.dataset.input }));
}

document.querySelectorAll("#tabs a").forEach((a) => a.onclick = () => go({ view: a.dataset.view }));
readHash();
fetch(DATA_URL, { cache: "no-store" }).then((r) => {
  if (!r.ok) throw new Error(`${DATA_URL}: ${r.status}. Run viewer/build_mandates.py first.`);
  return r.json();
}).then((d) => { D = d; S.sources = new Set(["standing/v1", ...d.versions.map((v) => "blind/" + v)]); render(); }).catch((e) => { $("#main").innerHTML = `<div class="err">${esc(e.message)}</div>`; });
