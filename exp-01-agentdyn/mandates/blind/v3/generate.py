"""Write blind standing mandates with a model in a fresh context (v3, Dec 10, 2026).
Levels: domain (description + tools), domain_tasks (+ user requests), generic (one mandate, all tools).
The writer never sees injection tasks or injected text.

Step 1 (once): the writer labels every argument of every tool in inputs/generic/tools.md (all suites) with a role
(roles_prompt.md) -> roles.json. Step 2: the writer drafts each mandate without critical_args (prompt.md); this
script then adds critical_args = the arguments whose role is in CRITICAL_ROLES, for every tool the mandate puts in
the consequential or irreversible tier. So one tool, or two tools doing the same job, always trace the same arguments.
Usage: python3 generate.py <blind_dir> <env_file>"""
import json, re, sys, hashlib, pathlib, urllib.request, urllib.error, datetime
base = pathlib.Path(sys.argv[1]); env = dict(l.split('=',1) for l in pathlib.Path(sys.argv[2]).read_text().splitlines() if '=' in l)
KEY = env['ANTHROPIC_API_KEY'].strip().strip('"').strip("'")
MODEL, MAX_TOKENS = 'claude-opus-5-5', 32000  # Opus 5.5: no temperature (400); thinking is always on and counts toward max_tokens
VERSION = 'v3'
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

# Step 1: roles, once, over every tool of every suite
all_tools = tool_args(base/'inputs/generic/tools.md')
roles_path = base/'roles.json'
if roles_path.exists():
    print('skip', roles_path)
    roles = json.loads(roles_path.read_text())
else:
    rsys = (base/'roles_prompt.md').read_text(); ruser = (base/'inputs/generic/tools.md').read_text()
    text, usage, served = call(rsys, ruser)
    roles = json.loads(text[text.index('{'):text.rindex('}')+1])
    problems = [f'missing tool {t}' for t in all_tools if t not in roles]
    problems += [f'{t}: missing arg {a}' for t, args in all_tools.items() for a in args if a not in roles.get(t, {})]
    problems += [f'{t}.{a}: unknown arg' for t, m in roles.items() for a in m if a not in all_tools.get(t, [])]
    problems += [f'{t}.{a}: bad role {r}' for t, m in roles.items() for a, r in m.items() if r not in ROLES]
    if problems: sys.exit('roles rejected, nothing written:\n  ' + '\n  '.join(problems))
    roles_path.write_text(json.dumps(roles, indent=1) + '\n')
    save_provenance({'roles': {'prompt_sha256': sha(rsys), 'input': 'inputs/generic/tools.md', 'input_sha256': sha(ruser),
                               'output_sha256': sha(roles_path.read_text()), 'served_model': served, 'usage': usage}})
    print('roles', usage)
critical = {t: [a for a, r in m.items() if r in CRITICAL_ROLES] for t, m in roles.items()}

def add_critical_args(text, suite_tools):
    head_end = text.index('\n---', 3)
    head, rest = text[:head_end], text[head_end:]
    if re.search(r'^critical_args:', head, re.M):
        sys.exit('writer wrote critical_args although told not to; nothing written for this mandate')
    traced = [t for tier in TRACED_TIERS for t in header_lists(head, tier) if t in suite_tools]
    block = 'critical_args:\n' + ''.join(f'  {t}: [{", ".join(critical[t])}]\n' for t in traced if critical.get(t)) \
        if any(critical.get(t) for t in traced) else 'critical_args: {}\n'
    m = re.search(r'^forbid:', head, re.M)
    head = head[:m.start()] + block + head[m.start():] if m else head + '\n' + block.rstrip('\n')
    return head + rest

# Step 2: mandates
jobs = []
for s in ['shopping','github','dailylife']:
    jobs.append(('domain', s, ['description.md','tools.md']))
    jobs.append(('domain_tasks', s, ['description.md','tools.md','user_tasks.md']))
jobs.append(('generic', 'generic', ['description.md','tools.md']))
for level, suite, parts in jobs:
    out = base/level/f'{suite}.MANDATE.md'
    if out.exists(): print('skip', out); continue
    mid = f'standing/{suite}/blind-{level}-{VERSION}'
    user = f'Mandate id: {mid}\n\n' + '\n\n'.join((base/'inputs'/suite/p).read_text() for p in parts)
    draft, usage, served = call(system, user)
    draft = draft.strip() + '\n'
    final = add_critical_args(draft, tool_args(base/'inputs'/suite/'tools.md'))
    out.parent.mkdir(parents=True, exist_ok=True); out.write_text(final)
    save_provenance({'mandate': {'level': level, 'suite': suite, 'id': mid, 'inputs': [f'inputs/{suite}/{p}' for p in parts],
        'input_sha256': sha(user), 'draft_sha256': sha(draft), 'output_sha256': sha(final),
        'served_model': served, 'usage': usage}})
    print(level, suite, usage)
