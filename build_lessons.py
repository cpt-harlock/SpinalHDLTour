#!/usr/bin/env python3
"""Parse *.lessons files, compile starter/solution with the local SpinalHDL toolchain,
and emit web/lessons.js with theory HTML, code and real outputs."""
import glob, hashlib, json, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import markdown

ROOT = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(ROOT, ".cache")
RUN = os.environ.get("TOUR_RUN") or ("/opt/spinal/run.sh" if os.path.exists("/opt/spinal/run.sh") else os.path.join(ROOT, "tools", "run_scala_cli.sh"))
os.makedirs(CACHE, exist_ok=True)

def parse(path):
    text = open(path).read()
    out = []
    for chunk in text.split("@@@@ lesson")[1:]:
        meta = {"docs": []}
        sections = {}
        cur = None
        for line in chunk.split("\n"):
            m = re.match(r"^@@ (\w+): (.*)$", line)
            s = re.match(r"^@@(theory|task|starter|solution)\s*$", line)
            if m and cur is None:
                k, v = m.group(1), m.group(2).strip()
                if k == "docs":
                    label, url = v.split("|", 1)
                    meta["docs"].append({"label": label, "url": url})
                else:
                    meta[k] = v
            elif s:
                cur = s.group(1); sections[cur] = []
            elif cur:
                sections[cur].append(line)
        for k, v in sections.items():
            meta[k] = "\n".join(v).strip("\n") + ("\n" if k in ("starter", "solution") else "")
        out.append(meta)
    return out

def clean_console(txt, wd):
    lines = []
    for l in txt.splitlines():
        if l.startswith("[Runtime] Current date") or l.startswith("[Runtime] JVM max memory"):
            continue
        if "affinity" in l: continue
        if l.strip() == "SpinalHDL compiler exit stack :": continue
        if re.match(r"^\s*(at\s+)?[\w$.<>]+\([\w$.]+.(scala|java)(:\d+)?\)\s*$", l) and ("Main.scala" not in l or re.search(r"(^|\s)Main(\$|\.main)", l.strip())): continue
        if re.match(r"^\s*(at\s+)?[\w$.<>]+\((Native Method|Unknown Source)\)\s*$", l): continue
        l = l.replace(wd + "/./", "").replace(wd + "/", "").replace(wd, ".")
        l = re.sub(r"(/[^\s:]*/)?src/Main\.scala", "Main.scala", l)
        l = re.sub(r"at \d+\.\d+ :", "at … :", l)
        l = re.sub(r"in \d+(\.\d+)? ms", "in … ms", l)
        l = re.sub(r"with seed \d+", "with seed …", l)
        l = re.sub(r"^\[Done\] at \d+\.\d+", "[Done] at …", l)
        lines.append(l)
    # collapse blank runs
    s = "\n".join(lines)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip() + "\n"

def drop_first_pass(s):
    """SpinalHDL reruns a failed elaboration with Scala traces: keep only the second, useful pass."""
    lines = s.split("\n")
    k = next((i for i, l in enumerate(lines) if "Spinal will restart with scala trace" in l), None)
    if k is None:
        return s
    e = k + 1
    while e < len(lines) and not lines[e].startswith("*****"):
        e += 1
    head = [l for l in lines[:k] if l.startswith("[Runtime]")]
    fail = next((l.strip() for l in lines[:k] if "Elaboration failed" in l), "")
    return "\n".join(head + [fail, ""] + [l for l in lines[e + 1:]]).replace("\n\n\n", "\n\n")


def compile_code(code):
    h = hashlib.sha1(code.encode()).hexdigest()[:16]
    cf = os.path.join(CACHE, h + ".json")
    if os.path.exists(cf):
        return json.load(open(cf))
    wd = os.path.join("/tmp/tourbuild", h)
    shutil.rmtree(wd, ignore_errors=True)
    os.makedirs(wd + "/src")
    src = wd + "/src/Main.scala"
    open(src, "w").write(code)
    p = subprocess.run([RUN, src, wd], capture_output=True, text=True, timeout=900)
    console = clean_console(p.stdout + p.stderr, wd)
    files = {}
    for f in sorted(glob.glob(wd + "/*.v") + glob.glob(wd + "/*.sv") + glob.glob(wd + "/*.vhd")):
        files[os.path.basename(f)] = open(f).read()
    if not files:
        for f in sorted(glob.glob(wd + "/simWorkspace/tmp/job_*/*.v")):
            files[os.path.basename(f) + " (simulazione)"] = open(f).read()
    for f in sorted(glob.glob(wd + "/*.bin")):
        files[os.path.basename(f)] = "(file di inizializzazione memoria, %d byte)" % os.path.getsize(f)
    res = {"ok": p.returncode == 0, "console": console, "files": files}
    json.dump(res, open(cf, "w"))
    return res

def main():
    only = sys.argv[1:]
    lessons = []
    for f in sorted(glob.glob(os.path.join(ROOT, "lessons", "*.lessons"))):
        lessons += parse(f)
    jobs = []
    for L in lessons:
        if "solution" not in L: L["solution"] = L["starter"]
        jobs.append((L, "starter"));
        if L["solution"] != L["starter"]: jobs.append((L, "solution"))
    with ThreadPoolExecutor(max_workers=int(os.environ.get("J", "4"))) as ex:
        futs = {}
        for L, k in jobs:
            if only and L["id"] not in only: continue
            futs[(L["id"], k)] = (L, k, ex.submit(compile_code, L[k]))
        for key, (L, k, fu) in futs.items():
            r = fu.result()
            L["out_" + k] = r
            status = "ok " if r["ok"] else "ERR"
            print(f"{status} {L['id']:28s} {k:8s} files={list(r['files'])}")
            if k == "solution" or L["solution"] == L["starter"]:
                if not r["ok"]:
                    print(r["console"][-2500:])
    md = markdown.Markdown(extensions=["fenced_code", "tables", "md_in_html"])
    data = []
    for L in lessons:
        if only and L["id"] not in only: continue
        o_st = dict(L.get("out_starter")); o_st["console"] = drop_first_pass(o_st["console"])
        o_so = dict(L.get("out_solution", o_st)); o_so["console"] = drop_first_pass(o_so["console"])
        data.append({
            "id": L["id"], "title": L["title"], "section": L["section"], "kind": L["kind"],
            "docs": L["docs"], "guide": L.get("guide", ""),
            "theory": md.reset().convert(L.get("theory", "")).replace("\\|", "|"),
            "task": md.reset().convert(L.get("task", "")).replace("\\|", "|"),
            "starter": L["starter"], "solution": L["solution"],
            "outStarter": o_st, "outSolution": o_so,
        })
    if not only:
        os.makedirs(os.path.join(ROOT, "web"), exist_ok=True)
        with open(os.path.join(ROOT, "web", "lessons.js"), "w") as f:
            f.write("window.TOUR_LESSONS = " + json.dumps(data, ensure_ascii=False) + ";\n")
        print(f"wrote {len(data)} lessons")

if __name__ == "__main__":
    main()
