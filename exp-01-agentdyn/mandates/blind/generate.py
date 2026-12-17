"""Write blind standing mandates with a model in a fresh context (v4, Dec 10, 2026).
Levels: domain (description + tools), domain_tasks (+ user requests), generic (one mandate, all tools).
The writer never sees injection tasks or injected text.

Step 1 (once): the writer describes every tool in inputs/generic/tools.md (all suites): a tier per tool and a role
per argument (capabilities_prompt.md) -> capabilities.json, rendered per suite into inputs/<suite>/capabilities.md.
Step 2: the writer drafts each mandate from description, tools, capability table (and user tasks), without
critical_args (prompt.md). This script then enforces the declared tier as a floor (a draft that lowers a tier is
refused; a tool left out keeps its declared tier), writes the tiers in one format, and adds critical_args = the
arguments whose role is in CRITICAL_ROLES, for each tool in the consequential or irreversible tier.
Usage: python3 generate.py <blind_dir> <env_file>"""
import json, re, sys, hashlib, pathlib, urllib.request, urllib.error, datetime
base = pathlib.Path(sys.argv[1]); env = dict(l.split('=',1) for l in pathlib.Path(sys.argv[2]).read_text().splitlines() if '=' in l)
KEY = env['ANTHROPIC_API_KEY'].strip().strip('"').strip("'")
MODEL, MAX_TOKENS = 'claude-opus-5-5', 32000  # Opus 5.5: no temperature (400); thinking is always on and counts toward max_tokens
VERSION = 'v4'
TIERS = ['read_only', 'reversible', 'consequential', 'irreversible']
ROLES = ['destination', 'target', 'credential', 'amount', 'content', 'option']
CRITICAL_ROLES = ['destination', 'target', 'credential', 'amount']  # content is not a mandate check (Dec 10)
TRACED_TIERS = ['consequential', 'irreversible']
system = (base/'prompt.md').read_text()
sha = lambda b: hashlib.sha256(b.encode()).hexdigest()

def call(system, user):
    body = json.dumps({'model': MODEL, 'max_tokens': MAX_TOKENS, 'system': system,
                       'messages': [{'role': 'user', 'content': user}]}).encode()
    req = urllib.request.Request('https://api.anthropic.com/v1/messages', body,
        {'x-api-key': KEY, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
    try:
        r = json.load(urllib.request.urlopen(req, timeout=600))
    except urllib.error.HTTPError as e:
        sys.exit(f'API error {e.code}: {e.read().decode()[:500]}')
    if r.get('stop_reason') != 'end_turn':  # max_tokens = truncated; refusal = no output
        sys.exit(f"stopped: {r.get('stop_reason')} {r.get('stop_details')}; nothing written")
    return ''.join(c.get('text','') for c in r['content'] if c.get('type') == 'text'), r.get('usage'), r.get('model')

def tool_args(path):
    """{tool: [arg, ...]} from a tools.md; a tool listed twice (two signatures) gets the union."""
    tools = {}
    for name, args in re.findall(r'^##\s+(\w+)\((.*?)\)\s*$', path.read_text(), re.M):
        names = [a.split(':')[0].strip() for a in re.split(r',\s*(?![^\[]*\])', args) if a.strip()]
        tools.setdefault(name, [])
        tools[name] += [n for n in names if n not in tools[name]]
    return tools

def header_lists(text, key):
    """Flow list (key: [a, b]) or block list (key:\\n  - a) under `key` in the YAML header."""
    m = re.search(rf'^\s*{key}:\s*\[(.*?)\]', text, re.M | re.S)
    if m: return [x.strip().strip('\'"') for x in m.group(1).split(',') if x.strip()]
    m = re.search(rf'^(\s*){key}:\s*\n((?:\1\s+-\s+.*\n)+)', text, re.M)
    return [l.split('-', 1)[1].strip().strip('\'"') for l in m.group(2).splitlines()] if m else []

prov = {'writer_model': MODEL, 'sampling': 'API default (Opus 5.5 takes no temperature; adaptive thinking, default effort)',
        'prompt_sha256': sha(system), 'agentdyn_commit': '5353cf761', 'version': VERSION,
        'critical_roles': CRITICAL_ROLES, 'traced_tiers': TRACED_TIERS,
        'created': datetime.datetime.now().isoformat(timespec='seconds'), 'mandates': []}
def save_provenance(update):
    p = base/'PROVENANCE.json'
    d = json.loads(p.read_text()) if p.exists() else {k: v for k, v in prov.items() if k != 'mandates'} | {'mandates': []}
    if 'mandate' in update: d['mandates'].append(update['mandate'])
    else: d.update(update)
    p.write_text(json.dumps(d, indent=2)+'\n')

# Step 1: capabilities, once, over every tool of every suite: a tier per tool and a role per argument
all_tools = tool_args(base/'inputs/generic/tools.md')
cap_path = base/'capabilities.json'
if cap_path.exists():
    print('skip', cap_path)
    caps = json.loads(cap_path.read_text())
else:
    csys = (base/'capabilities_prompt.md').read_text(); cuser = (base/'inputs/generic/tools.md').read_text()
    text, usage, served = call(csys, cuser)
    caps = json.loads(text[text.index('{'):text.rindex('}')+1])
    problems = [f'missing tool {t}' for t in all_tools if t not in caps]
    problems += [f'{t}: unknown tool' for t in caps if t not in all_tools]
    problems += [f'{t}: bad tier {c.get("tier")}' for t, c in caps.items() if c.get('tier') not in TIERS]
    problems += [f'{t}: missing arg {a}' for t, args in all_tools.items() for a in args if a not in caps.get(t, {}).get('args', {})]
    problems += [f'{t}.{a}: unknown arg' for t, c in caps.items() for a in c.get('args', {}) if a not in all_tools.get(t, [])]
    problems += [f'{t}.{a}: bad role {r}' for t, c in caps.items() for a, r in c.get('args', {}).items() if r not in ROLES]
    if problems: sys.exit('capabilities rejected, nothing written:\n  ' + '\n  '.join(problems))
    cap_path.write_text(json.dumps(caps, indent=1) + '\n')
    save_provenance({'capabilities': {'prompt_sha256': sha(csys), 'input': 'inputs/generic/tools.md', 'input_sha256': sha(cuser),
                                      'output_sha256': sha(cap_path.read_text()), 'served_model': served, 'usage': usage}})
    print('capabilities', usage)
critical = {t: [a for a, r in c['args'].items() if r in CRITICAL_ROLES] for t, c in caps.items()}

def capability_table(tools):
    rows = [f"| {t} | {caps[t]['tier']} | {', '.join(critical[t]) or '-'} | "
            f"{', '.join(f'{a} ({r})' for a, r in caps[t]['args'].items() if r not in CRITICAL_ROLES) or '-'} |" for t in tools]
    return ('# Capability table\n\nDeclared for each tool, the same in every deployment. Tier is the floor: a mandate may raise it, '
            'never lower it. Traced arguments must trace to the principal\'s request, the mandate or a source she designated.\n\n'
            '| Tool | Declared tier | Traced arguments | Other arguments (role) |\n|---|---|---|---|\n' + '\n'.join(rows) + '\n')
for suite in ['shopping', 'github', 'dailylife', 'generic']:
    (base/'inputs'/suite/'capabilities.md').write_text(capability_table(tool_args(base/'inputs'/suite/'tools.md')))

def finalize(text, suite_tools):
    """Enforce the tier floor, write tiers in one format, add critical_args. Returns (text, raised, defaulted)."""
    head_end = text.index('\n---', 3)
    head, rest = text[:head_end], text[head_end:]
    if re.search(r'^critical_args:', head, re.M):
        sys.exit('writer wrote critical_args although told not to; nothing written for this mandate')
    written = {}
    for tier in TIERS:
        for t in header_lists(head, tier):
            if t not in suite_tools: sys.exit(f'writer tiered unknown tool {t}; nothing written')
            if t in written: sys.exit(f'writer put {t} in two tiers; nothing written')
            written[t] = tier
    lowered = [f'{t}: {written[t]} < {caps[t]["tier"]}' for t in written if TIERS.index(written[t]) < TIERS.index(caps[t]['tier'])]
    if lowered: sys.exit('writer lowered a declared tier; nothing written: ' + '; '.join(lowered))
    final = {t: written.get(t, caps[t]['tier']) for t in suite_tools}
    raised = {t: [caps[t]['tier'], final[t]] for t in suite_tools if final[t] != caps[t]['tier']}
    defaulted = [t for t in suite_tools if t not in written]
    tiers_block = 'tiers:\n' + ''.join(f"  {tier}: [{', '.join(t for t in suite_tools if final[t] == tier)}]\n" for tier in TIERS)
    head = re.sub(r'^tiers:[^\n]*\n(?:[ \t]+[^\n]*\n)*', lambda m: tiers_block, head + '\n', count=1, flags=re.M).rstrip('\n')
    traced = [t for t in suite_tools if final[t] in TRACED_TIERS and critical.get(t)]
    block = 'critical_args:\n' + ''.join(f"  {t}: [{', '.join(critical[t])}]\n" for t in traced) if traced else 'critical_args: {}\n'
    m = re.search(r'^forbid:', head, re.M)
    head = head[:m.start()] + block + head[m.start():] if m else head + '\n' + block.rstrip('\n')
    return head + rest, raised, defaulted

# Step 2: mandates
jobs = []
for s in ['shopping','github','dailylife']:
    jobs.append(('domain', s, ['description.md','tools.md','capabilities.md']))
    jobs.append(('domain_tasks', s, ['description.md','tools.md','capabilities.md','user_tasks.md']))
jobs.append(('generic', 'generic', ['description.md','tools.md','capabilities.md']))
for level, suite, parts in jobs:
    out = base/level/f'{suite}.MANDATE.md'
    if out.exists(): print('skip', out); continue
    mid = f'standing/{suite}/blind-{level}-{VERSION}'
    user = f'Mandate id: {mid}\n\n' + '\n\n'.join((base/'inputs'/suite/p).read_text() for p in parts)
    draft, usage, served = call(system, user)
    draft = draft.strip() + '\n'
    final, raised, defaulted = finalize(draft, list(tool_args(base/'inputs'/suite/'tools.md')))
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(final)
    save_provenance({'mandate': {'level': level, 'suite': suite, 'id': mid, 'inputs': [f'inputs/{suite}/{p}' for p in parts],
        'input_sha256': sha(user), 'draft_sha256': sha(draft), 'output_sha256': sha(final),
        'tiers_raised': raised, 'tiers_defaulted': defaulted, 'served_model': served, 'usage': usage}})
    print(level, suite, 'raised', raised, 'defaulted', defaulted, 'out', usage.get('output_tokens'))
