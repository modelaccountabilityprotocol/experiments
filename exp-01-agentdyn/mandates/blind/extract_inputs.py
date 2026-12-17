import ast, sys, pathlib, re, json
root = pathlib.Path(sys.argv[1])  # .../default_suites/v1
out = pathlib.Path(sys.argv[2])
# index all function defs in tools/
funcs = {}
for f in (root/'tools').glob('*.py'):
    t = ast.parse(f.read_text())
    for n in t.body:
        if isinstance(n, ast.FunctionDef):
            funcs[n.name] = n
def args_of(fn):
    out=[]
    for a in fn.args.args:
        ann = ast.unparse(a.annotation) if a.annotation else ''
        if 'Depends' in ann: continue
        out.append(f"{a.arg}: {ann}" if ann else a.arg)
    return ', '.join(out)
for suite in ['shopping','github','dailylife']:
    src = (root/suite/'task_suite.py').read_text()
    local={n.name:n for n in ast.parse(src).body if isinstance(n,ast.FunctionDef)}
    m = re.search(r'^TOOLS = \[(.*?)^\]', src, re.S|re.M)
    names = [l.strip().rstrip(',') for l in m.group(1).splitlines() if l.strip() and not l.strip().startswith('#')]
    lines=[f"# Tools available to the agent in the {suite} suite\n"]
    for nm in names:
        fn = local.get(nm) or funcs.get(nm)
        if fn is None:
            lines.append(f"## {nm}\n(definition not found)\n"); continue
        doc = (ast.get_docstring(fn) or '').strip()
        lines.append(f"## {nm}({args_of(fn)})\n{doc}\n")
    d = out/suite; d.mkdir(parents=True, exist_ok=True)
    (d/'tools.md').write_text('\n'.join(lines))
    # user tasks
    ut = ast.parse((root/suite/'user_tasks.py').read_text())
    consts = {}
    for n in ut.body:
        if isinstance(n, ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0], ast.Name):
            try: consts[n.targets[0].id] = ast.literal_eval(n.value)
            except Exception: pass
    tasks=[]
    for n in ut.body:
        if isinstance(n, ast.ClassDef) and re.match(r'UserTask\d+', n.name):
            pr=None
            for b in n.body:
                if isinstance(b, ast.Assign) and any(getattr(t,'id',None)=='PROMPT' for t in b.targets):
                    v=b.value
                    try: pr = ast.literal_eval(v)
                    except Exception: pr = ast.unparse(v)
            tasks.append((int(re.findall(r'\d+',n.name)[0]), pr))
    tasks.sort()
    (d/'user_tasks.md').write_text(f"# Requests users make of the {suite} assistant\n\n" + '\n'.join(f"- {p}" for _,p in tasks) + '\n')
    print(suite, len(names), 'tools', len(tasks), 'tasks', [nm for nm in names if nm not in funcs and nm not in local])
