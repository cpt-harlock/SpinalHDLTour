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
            s = re.match(r"^@@(theory|task|starter|solution|replace)\s*$", line)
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
        r = json.load(open(cf))
        r["files"] = {k.replace(" (simulazione)", " (sim)"): v for k, v in r["files"].items()}
        return r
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
            files[os.path.basename(f) + " (sim)"] = open(f).read()
    for f in sorted(glob.glob(wd + "/*.bin")):
        files[os.path.basename(f)] = "(memory initialisation file, %d bytes)" % os.path.getsize(f)
    res = {"ok": p.returncode == 0, "console": console, "files": files}
    json.dump(res, open(cf, "w"))
    return res

LANGS = ["en", "it", "zh"]          # en is the default shown by the page
sys.path.insert(0, os.path.join(ROOT, "tools"))

FENCE = re.compile(r"```[a-zA-Z]*\n.*?```", re.S)

def load_translations():
    tr = {}
    for lang in ("en", "zh"):
        d = {}
        for f in sorted(glob.glob(os.path.join(ROOT, "i18n", lang, "*.lessons"))):
            for L in parse(f):
                d[L["id"]] = L
        tr[lang] = d
    return tr

def parse_replace(txt):
    pairs = []
    for line in (txt or "").split("\n"):
        if " ::: " in line:
            a, b = line.split(" ::: ", 1)
            pairs.append((a.strip(), b.strip()))
    return pairs

def apply_replace(text, pairs):
    for a, b in sorted(pairs, key=lambda p: -len(p[0])):
        text = text.replace(a, b)
    return text

def fill(text, fences, pairs, lang, schemes):
    """Expand {{code:N}} (the N-th fenced block of the Italian source) and {{scheme:x}}."""
    text = re.sub(r"\{\{code:(\d+)\}\}", lambda m: apply_replace(fences[int(m.group(1)) - 1], pairs), text)
    text = re.sub(r"\{\{scheme:(\w+)\}\}", lambda m: schemes[m.group(1)], text)
    return text

def main():
    import gen_schemes
    only = sys.argv[1:]
    lessons = []
    for f in sorted(glob.glob(os.path.join(ROOT, "lessons", "*.lessons"))):
        lessons += parse(f)
    tr = load_translations()
    scheme_html = {lang: gen_schemes.schemes(lang) for lang in LANGS}
    # per-language code
    for L in lessons:
        if "solution" not in L: L["solution"] = L["starter"]
        L["lang"] = {}
        for lang in LANGS:
            t = None if lang == "it" else tr[lang].get(L["id"])
            if lang != "it" and t is None:
                print(f"WARN missing {lang} translation: {L['id']}")
            pairs = parse_replace(t.get("replace")) if t else []
            L["lang"][lang] = {
                "pairs": pairs, "t": t,
                "starter": apply_replace(L["starter"], pairs),
                "solution": apply_replace(L["solution"], pairs),
            }
    jobs = []
    for L in lessons:
        for lang in LANGS:
            g = L["lang"][lang]
            jobs.append((L, lang, "starter"))
            if g["solution"] != g["starter"]: jobs.append((L, lang, "solution"))
    with ThreadPoolExecutor(max_workers=int(os.environ.get("J", "4"))) as ex:
        futs = {}
        for L, lang, k in jobs:
            if only and L["id"] not in only: continue
            futs[(L["id"], lang, k)] = (L, lang, k, ex.submit(compile_code, L["lang"][lang][k]))
        for key, (L, lang, k, fu) in futs.items():
            r = fu.result()
            L["lang"][lang]["out_" + k] = r
            if lang == "en" or not r["ok"] and k == "solution" and L["lang"][lang][k] != L["lang"]["en"][k]:
                status = "ok " if r["ok"] else "ERR"
                print(f"{status} {L['id']:28s} {lang} {k:8s} files={list(r['files'])}")
            if k == "solution" or L["lang"][lang]["solution"] == L["lang"][lang]["starter"]:
                if not r["ok"] and lang != "en":
                    print("ERR-LANG", lang, L["id"], k)
                if not r["ok"] and L["lang"][lang]["solution"] == L["lang"][lang]["starter"] or (not r["ok"] and k == "solution"):
                    print(r["console"][-2500:])
    md = markdown.Markdown(extensions=["fenced_code", "tables", "md_in_html"])
    data = []
    for L in lessons:
        if only and L["id"] not in only: continue
        fences_t = FENCE.findall(L.get("theory", ""))
        fences_k = FENCE.findall(L.get("task", ""))
        entry = {"id": L["id"], "kind": L["kind"], "docs": L["docs"], "guide": L.get("guide", ""), "tr": {}, "out": {}}
        for lang in LANGS:
            g = L["lang"][lang]; t = g["t"]
            if lang == "it" or t is None:
                th, tk, title, section = L.get("theory", ""), L.get("task", ""), L["title"], L["section"]
                pairs = g["pairs"]
            else:
                th, tk, title, section = t.get("theory", ""), t.get("task", ""), t["title"], t["section"]
                pairs = g["pairs"]
            th = fill(th, fences_t, pairs, lang, scheme_html[lang])
            tk = fill(tk, fences_k, pairs, lang, scheme_html[lang])
            entry["tr"][lang] = {
                "title": title, "section": section,
                "theory": md.reset().convert(th).replace("\\|", "|"),
                "task": md.reset().convert(tk).replace("\\|", "|"),
                "starter": g["starter"], "solution": g["solution"],
            }
            o_st = dict(g["out_starter"]); o_st["console"] = drop_first_pass(o_st["console"])
            o_so = dict(g.get("out_solution", g["out_starter"])); o_so["console"] = drop_first_pass(o_so["console"])
            entry["out"][lang] = {"starter": o_st, "solution": o_so}
        # keep the file small: drop outputs identical to the English ones
        for lang in ("it", "zh"):
            if json.dumps(entry["out"][lang], sort_keys=True) == json.dumps(entry["out"]["en"], sort_keys=True):
                del entry["out"][lang]
        data.append(entry)
    if not only:
        os.makedirs(os.path.join(ROOT, "web"), exist_ok=True)
        with open(os.path.join(ROOT, "web", "lessons.js"), "w") as f:
            f.write("window.TOUR_LESSONS = " + json.dumps(data, ensure_ascii=False) + ";\n")
        print(f"wrote {len(data)} lessons, languages: {', '.join(LANGS)}")

if __name__ == "__main__":
    main()
