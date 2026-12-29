#!/usr/bin/env python3
"""Vega launcher (cross-platform, Python 3.9+ standard library only).

Serves VEGA.html on http://127.0.0.1:8765 and provides the small local API the page uses:
  /state /save /files /file /delete /wipe   per-user data, ONLY under ./data (or $VEGA_DATA)
  /cad/status /cad/build                    runs cad_runner.py (build123d) as a child process
  /ddg /fetch /osiris/*                     simple network proxies (the browser cannot call these directly)
  /docs/<name>                              the legal documents shipped with Vega

Privacy: the server listens on loopback only, writes nothing outside the data folder, sends no telemetry and does
not log URLs, queries or request bodies.
"""
import base64, ipaddress, json, os, re, shutil, socket, subprocess, sys, tempfile, threading, urllib.error, urllib.parse, urllib.request, uuid, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.abspath(os.environ.get("VEGA_DATA") or os.path.join(ROOT, "data"))
PORT = int(os.environ.get("VEGA_PORT") or 8765)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36"
DOCS = {"privacy": "docs/PRIVACY.md", "terms": "docs/TERMS.md", "notices": "docs/THIRD_PARTY_NOTICES.md",
        "license": "LICENSE", "security": "SECURITY.md"}
MAX_BODY = 80 * 1024 * 1024


def state_file(): return os.path.join(DATA, "vega_state.json")
def proj_root(): return os.path.join(DATA, "projects")
def tmp_root(): return os.path.join(DATA, "tmp")


def safe_name(t): return re.sub(r"[^A-Za-z0-9._ -]", "_", str(t or ""))[:120]


def proj_dir(pid):
    pid = re.sub(r"[^A-Za-z0-9_-]", "", str(pid or ""))
    if not pid: raise ValueError("bad project")
    return os.path.join(proj_root(), pid)


def inside(path, root):
    root = os.path.realpath(root); path = os.path.realpath(path)
    return path == root or path.startswith(root + os.sep)


def cad_python():
    for rel in (os.path.join(".venv_cad", "Scripts", "python.exe"), os.path.join(".venv_cad", "bin", "python")):
        p = os.path.join(ROOT, rel)
        if os.path.exists(p): return p
    return sys.executable


def run_py(args, timeout, cwd):
    env = dict(os.environ)
    if os.environ.get("VEGA_CAD_PYTHONPATH"): env["PYTHONPATH"] = os.environ["VEGA_CAD_PYTHONPATH"]
    try:
        r = subprocess.run([cad_python()] + args, capture_output=True, text=True, timeout=timeout, cwd=cwd, env=env)
        return r.returncode == 0, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return False, "", "timed out"
    except Exception as e:
        return False, "", str(e)


def public_host(host):
    """SSRF guard for /fetch: refuse anything that resolves to a private, loopback or link-local address."""
    try:
        for fam, _, _, _, sa in socket.getaddrinfo(host, None):
            ip = ipaddress.ip_address(sa[0].split("%")[0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified: return False
        return True
    except Exception:
        return False


class NoRedirectToPrivate(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        u = urllib.parse.urlparse(newurl)
        if u.scheme not in ("http", "https") or not public_host(u.hostname or ""): raise urllib.error.URLError("blocked redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def http_get(url, headers=None, timeout=30, limit=6 * 1024 * 1024):
    req = urllib.request.Request(url, headers=dict({"User-Agent": UA}, **(headers or {})))
    opener = urllib.request.build_opener(NoRedirectToPrivate)
    with opener.open(req, timeout=timeout) as r:
        return r.read(limit), r.headers.get("Content-Type", "")


class Handler(BaseHTTPRequestHandler):
    server_version = "Vega"
    protocol_version = "HTTP/1.1"

    def log_message(self, *a): pass   # privacy: never log URLs, queries or bodies

    # ---- plumbing
    def send_bytes(self, code, body, ctype="application/json; charset=utf-8", extra=None):
        if isinstance(body, str): body = body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store"); self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD": self.wfile.write(body)

    def json_body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY: raise ValueError("body too large")
        raw = self.rfile.read(n) if n else b""
        return json.loads(raw.decode("utf-8") or "{}")

    def allowed(self):
        host = (self.headers.get("Host") or "").lower()
        if host not in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"): return False      # DNS-rebinding guard
        o = self.headers.get("Origin")
        if o and o not in (f"http://127.0.0.1:{PORT}", f"http://localhost:{PORT}"): return False   # other websites
        if (self.headers.get("Sec-Fetch-Site") or "same-origin") == "cross-site": return False
        return True

    def do_GET(self): self.route()
    def do_POST(self): self.route()
    def do_HEAD(self): self.route()

    def route(self):
        if not self.allowed(): return self.send_bytes(403, "{}")
        u = urllib.parse.urlparse(self.path); p = u.path; q = urllib.parse.parse_qs(u.query); m = self.command
        try:
            if p in ("/", "/index.html"): return self.page()
            if p.startswith("/docs/"): return self.doc(p[6:])
            if p.startswith("/osiris/"):
                b, _ = http_get("https://osirisai.live/api/" + p[8:] + ("?" + u.query if u.query else ""), {"User-Agent": "Mozilla/5.0 (Vega)"}, 90)
                return self.send_bytes(200, b)
            if p == "/ddg": return self.ddg(q.get("q", [""])[0])
            if p == "/fetch": return self.fetch(q.get("u", [""])[0])
            if p == "/cad/status": return self.cad_status()
            if p == "/cad/build" and m == "POST": return self.cad_build()
            if p == "/state": return self.state(m)
            if p == "/save" and m == "POST": return self.save()
            if p == "/files": return self.files(q.get("project", [""])[0])
            if p == "/file": return self.file(q.get("project", [""])[0], q.get("name", [""])[0])
            if p == "/delete" and m == "POST": return self.delete()
            if p == "/wipe" and m == "POST": return self.wipe()
            return self.send_bytes(404, "{}")
        except (BrokenPipeError, ConnectionResetError): pass
        except Exception:
            try: self.send_bytes(502, "{}")      # no error details: they could contain URLs or paths
            except Exception: pass

    # ---- routes
    def page(self):
        f = os.path.join(ROOT, "VEGA.html")
        self.send_bytes(200, open(f, "rb").read(), "text/html; charset=utf-8")

    def doc(self, name):
        rel = DOCS.get(re.sub(r"[^a-z]", "", name.lower()))
        f = os.path.join(ROOT, rel) if rel else None
        if not f or not os.path.isfile(f): return self.send_bytes(404, "not found", "text/plain; charset=utf-8")
        self.send_bytes(200, open(f, "rb").read(), "text/plain; charset=utf-8")

    def ddg(self, term):
        h, _ = http_get("https://duckduckgo.com/?q=" + urllib.parse.quote(term) + "&iax=images&ia=images", timeout=30)
        m = re.search(r"vqd=[\"']?([\d-]+)", h.decode("utf-8", "ignore"))
        b, _ = http_get("https://duckduckgo.com/i.js?l=us-en&o=json&q=" + urllib.parse.quote(term) + "&vqd=" + (m.group(1) if m else "") + "&f=,,,,,&p=1",
                        {"Referer": "https://duckduckgo.com/"}, 30)
        self.send_bytes(200, b)

    def fetch(self, url):
        u = urllib.parse.urlparse(url)
        if u.scheme not in ("http", "https") or not u.hostname or not public_host(u.hostname): return self.send_bytes(403, "blocked", "text/plain")
        b, ct = http_get(url, {"Accept-Language": "en"}, 20, 3 * 1024 * 1024)
        self.send_bytes(200, b.decode("utf-8", "replace"), "text/html; charset=utf-8")

    def cad_status(self):
        ok, _, err = run_py(["-c", "import build123d"], 90, ROOT)
        self.send_bytes(200, json.dumps({"ok": ok, "detail": "" if ok else "build123d is not installed (run setup_cad.bat or setup_cad.sh)"}))

    def cad_build(self):
        code = str(self.json_body().get("code", ""))
        os.makedirs(tmp_root(), exist_ok=True)
        job = os.path.join(tmp_root(), uuid.uuid4().hex); os.makedirs(job)
        try:
            src = os.path.join(job, "model_src.py"); out = os.path.join(job, "out")
            open(src, "w", encoding="utf-8").write(code)
            ok, _, err = run_py([os.path.join(ROOT, "cad_runner.py"), src, out], 120, job)
            mf = os.path.join(out, "meta.json")
            if ok and os.path.exists(mf):
                files = {n: base64.b64encode(open(os.path.join(out, n), "rb").read()).decode() for n in os.listdir(out) if n != "meta.json"}
                meta = json.load(open(mf, encoding="utf-8"))
                return self.send_bytes(200, json.dumps({"meta": meta, "files": files}))
            self.send_bytes(422, (err or "CAD engine failed")[:2000], "text/plain; charset=utf-8")
        finally:
            shutil.rmtree(job, ignore_errors=True)

    def state(self, m):
        f = state_file()
        if m == "POST":
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n)
            json.loads(raw.decode("utf-8") or "{}")           # must be valid JSON
            os.makedirs(DATA, exist_ok=True)
            with open(f, "wb") as fh: fh.write(raw)
            return self.send_bytes(200, "{}")
        self.send_bytes(200, open(f, "rb").read() if os.path.exists(f) else "{}")

    def save(self):
        j = self.json_body(); pd = proj_dir(j.get("project")); name = safe_name(j.get("name"))
        if not name or name.startswith("."): raise ValueError("bad name")
        os.makedirs(pd, exist_ok=True); target = os.path.join(pd, name)
        if not inside(target, pd): raise ValueError("blocked")
        if j.get("b64"): data = base64.b64decode(j["b64"])
        else: data = str(j.get("text", "")).encode("utf-8")
        with open(target, "wb") as fh: fh.write(data)
        self.send_bytes(200, json.dumps({"ok": True, "name": name, "path": "data/projects/%s/%s" % (os.path.basename(pd), name)}))

    def files(self, project):
        pd = proj_dir(project); out = []
        if os.path.isdir(pd):
            for n in sorted(os.listdir(pd)):
                fp = os.path.join(pd, n)
                if os.path.isfile(fp): out.append({"name": n, "size": os.path.getsize(fp), "time": __import__("datetime").datetime.utcfromtimestamp(os.path.getmtime(fp)).isoformat() + "Z"})
        self.send_bytes(200, json.dumps({"files": out}))

    def file(self, project, name):
        pd = proj_dir(project); target = os.path.join(pd, safe_name(name))
        if not inside(target, pd) or not os.path.isfile(target): return self.send_bytes(404, "{}")
        self.send_bytes(200, open(target, "rb").read(), "application/octet-stream")

    def delete(self):
        j = self.json_body(); pd = proj_dir(j.get("project")); target = os.path.join(pd, safe_name(j.get("name")))
        if not inside(target, pd) or not os.path.isfile(target): return self.send_bytes(404, "{}")
        os.remove(target); self.send_bytes(200, '{"ok":true}')

    def wipe(self):
        """Erase everything Vega stored for this user. The page asks for explicit confirmation first."""
        if self.json_body().get("confirm") != "ERASE": return self.send_bytes(400, "{}")
        if os.path.isdir(DATA) and os.path.basename(DATA): shutil.rmtree(DATA, ignore_errors=True)
        self.send_bytes(200, '{"ok":true}')


def make_server(port=None):
    global PORT
    if port: PORT = port
    return ThreadingHTTPServer(("127.0.0.1", PORT), Handler)


def main():
    global PORT
    args = sys.argv[1:]
    if "--port" in args: PORT = int(args[args.index("--port") + 1])
    try: srv = make_server()
    except OSError:
        print(f"Port {PORT} is busy. Close any other Vega window, or run: python start_vega.py --port 8766"); sys.exit(1)
    print(f"Vega is running at http://localhost:{PORT}  -  keep this window open while you use it.")
    print(f"Your data is stored only in: {DATA}")
    if "--no-browser" not in args: threading.Timer(0.6, lambda: webbrowser.open(f"http://localhost:{PORT}/")).start()
    try: srv.serve_forever()
    except KeyboardInterrupt: print("\nStopped.")


if __name__ == "__main__":
    main()
