import sys,re,glob,importlib.util
spec=importlib.util.spec_from_file_location('bl','/home/claude/spinal-tour/build_lessons.py'); bl=importlib.util.module_from_spec(spec); spec.loader.exec_module(bl)
F=re.compile(r"```[a-zA-Z]*\n.*?```",re.S)
f=sys.argv[1]
for L in bl.parse(f):
    print("=== id:",L['id'],"| title:",L['title'],"| section:",L['section'],"| kind:",L['kind'])
    for k in ('theory','task'):
        n=[0]
        def sub(m):
            n[0]+=1; first=m.group(0).split('\n')[1][:50]
            return "{{code:%d}}  <<%s>>"%(n[0],first)
        print("--",k); print(F.sub(sub,L.get(k,'')))
    cm=set()
    for ln in (L.get('starter','')+L.get('solution','')+''.join(F.findall(L.get('theory','')))+''.join(F.findall(L.get('task',''))) ).split('\n'):
        m=re.search(r'//.*',ln)
        if m: cm.add(m.group(0))
    if cm: print("-- comments:",sorted(cm))
