#!/usr/bin/env python3
"""Runner locale per il Tour di SpinalHDL.

Serve la pagina del tour e compila il codice dell'editor con SpinalHDL vero,
tramite scala-cli. Ascolta solo su 127.0.0.1 e accetta richieste solo dalla
propria pagina.

    python3 tour_server.py [--port 8765] [--spinal-version 1.15.0]
"""
import argparse, glob, json, os, re, shutil, subprocess, sys, tempfile, threading, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "web") if os.path.isdir(os.path.join(HERE, "web")) else os.path.join(HERE, "..", "web")
STATE = os.path.join(os.path.expanduser("~"), ".cache", "spinal-tour")
LOCK = threading.Lock()

PROJECT_TEMPLATE = """//> using scala 2.12.18
//> using dep com.github.spinalhdl::spinalhdl-core:{v}
//> using dep com.github.spinalhdl::spinalhdl-lib:{v}
//> using plugin com.github.spinalhdl::spinalhdl-idsl-plugin:{v}
//> using options -language:reflectiveCalls
"""


def clean_console(txt, wd):
    out = []
    for l in txt.splitlines():
        if l.startswith("[Runtime] Current date") or l.startswith("[Runtime] JVM max memory"):
            continue
        if l.strip() == "SpinalHDL compiler exit stack :":
            continue
        if re.match(r"^\s*(at\s+)?[\w$.<>]+\([\w$.]+\.(scala|java)(:\d+)?\)\s*$", l) and (
                "Main.scala" not in l or re.search(r"(^|\s)Main(\$|\.main)", l.strip())):
            continue
        if re.match(r"^\s*(at\s+)?[\w$.<>]+\((Native Method|Unknown Source)\)\s*$", l):
            continue
        l = l.replace(wd + "/./", "").replace(wd + "/", "").replace(wd, ".")
        l = re.sub(r"(/[^\s:]*/)?src/Main\.scala", "Main.scala", l)
        out.append(l)
    s = re.sub(r"\n{3,}", "\n\n", "\n".join(out))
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


def compile_and_run(code, version, timeout):
    src = os.path.join(STATE, "src")
    os.makedirs(src, exist_ok=True)
    with open(os.path.join(src, "project.scala"), "w") as f:
        f.write(PROJECT_TEMPLATE.format(v=version))
    with open(os.path.join(src, "Main.scala"), "w") as f:
        f.write(code)
    wd = os.path.join(STATE, "out")
    shutil.rmtree(wd, ignore_errors=True)
    os.makedirs(wd)
    cmd = ["scala-cli", "run", src, "--main-class", "Main"]
    try:
        p = subprocess.run(cmd, cwd=wd, capture_output=True, text=True, timeout=timeout)
        rc, log = p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        rc, log = 1, (e.stdout or "") + (e.stderr or "") + "\n[Error] timeout dopo %d s\n" % timeout
    files = {}
    for f in sorted(glob.glob(wd + "/*.v") + glob.glob(wd + "/*.sv") + glob.glob(wd + "/*.vhd")):
        files[os.path.basename(f)] = open(f, errors="replace").read()
    if not files:
        for f in sorted(glob.glob(wd + "/simWorkspace/tmp/job_*/*.v")):
            files[os.path.basename(f) + " (simulazione)"] = open(f, errors="replace").read()
    for f in sorted(glob.glob(wd + "/*.bin")):
        files[os.path.basename(f)] = "(file di inizializzazione memoria, %d byte)" % os.path.getsize(f)
    return {"ok": rc == 0, "console": drop_first_pass(clean_console(log, wd)), "files": files}


class Handler(SimpleHTTPRequestHandler):
    server_version = "SpinalTour/1"

    def __init__(self, *a, **k):
        super().__init__(*a, directory=WEB, **k)

    def log_message(self, fmt, *args):
        if "/api/" in str(args[0] if args else ""):
            sys.stderr.write("%s\n" % (fmt % args))

    def _trusted(self):
        host = self.headers.get("Host", "")
        port = self.server.server_address[1]
        if host not in ("127.0.0.1:%d" % port, "localhost:%d" % port):
            return False                       # protezione da DNS rebinding
        origin = self.headers.get("Origin")
        if origin and origin not in ("http://127.0.0.1:%d" % port, "http://localhost:%d" % port):
            return False                       # niente richieste da altri siti
        return self.headers.get("X-Spinal-Tour") == "1"

    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/api/"):
            if not self._trusted():
                return self._json(403, {"error": "forbidden"})
            if self.path == "/api/health":
                return self._json(200, {"tour": "spinal", "spinal": self.server.version,
                                        "verilator": shutil.which("verilator") is not None})
            return self._json(404, {"error": "not found"})
        return super().do_GET()

    def do_POST(self):
        if self.path != "/api/run" or not self._trusted():
            return self._json(403, {"error": "forbidden"})
        n = int(self.headers.get("Content-Length", "0"))
        if n > 512 * 1024:
            return self._json(413, {"error": "codice troppo lungo"})
        try:
            code = json.loads(self.rfile.read(n))["code"]
        except Exception:
            return self._json(400, {"error": "richiesta non valida"})
        with LOCK:
            t0 = time.time()
            res = compile_and_run(code, self.server.version, self.server.timeout)
            sys.stderr.write("run: %s in %.1f s\n" % ("ok" if res["ok"] else "errore", time.time() - t0))
        return self._json(200, res)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--spinal-version", default=os.environ.get("SPINAL_VERSION", "1.15.0"))
    ap.add_argument("--timeout", type=int, default=600, help="secondi massimi per una esecuzione")
    a = ap.parse_args()
    if not shutil.which("scala-cli"):
        sys.exit("scala-cli non trovato nel PATH: installalo da https://scala-cli.virtuslab.org/install")
    if not shutil.which("verilator"):
        print("Nota: verilator non trovato, le lezioni di simulazione falliranno.")
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    srv.version, srv.timeout = a.spinal_version, a.timeout
    print("Tour di SpinalHDL su http://127.0.0.1:%d  (SpinalHDL %s, Ctrl+C per uscire)" % (a.port, a.spinal_version))
    print("La prima esecuzione scarica le dipendenze da Maven Central: può richiedere un minuto.")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
