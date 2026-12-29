"""TEST DOUBLE for start_vega.ps1. Serves VEGA.html and fakes the launcher routes so the page can be
driven by Playwright. The "CAD engine" here only evaluates the UPPER_CASE parameters in the generated code
and writes a real box STL of that size. It proves nothing about build123d: it exists to exercise the UI,
the version history, the parametric edit path and the measured validation. Run: python3 mock_server.py [port]"""
import base64, http.server, json, math, os, re, struct, sys, urllib.parse, hashlib

ROOT = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(ROOT, "..", "VEGA.html")
STATE = {}
FILES = {}   # project -> {name: bytes}
LOG = []     # requests seen, for assertions

def box_tris(x0, y0, z0, x1, y1, z1):
    v = [(x0,y0,z0),(x1,y0,z0),(x1,y1,z0),(x0,y1,z0),(x0,y0,z1),(x1,y0,z1),(x1,y1,z1),(x0,y1,z1)]
    f = [(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),(1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    return [[v[a], v[b], v[c]] for a, b, c in f]

def stl(tris):
    out = bytearray(b"mock".ljust(80, b" ")) + struct.pack("<I", len(tris))
    for t in tris:
        a, b, c = t
        u = [b[i]-a[i] for i in range(3)]; w = [c[i]-a[i] for i in range(3)]
        n = [u[1]*w[2]-u[2]*w[1], u[2]*w[0]-u[0]*w[2], u[0]*w[1]-u[1]*w[0]]
        l = math.sqrt(sum(k*k for k in n)) or 1
        out += struct.pack("<3f", *[k/l for k in n])
        for p in t: out += struct.pack("<3f", *p)
        out += b"\0\0"
    return bytes(out)

def build(code):
    if "BREAK_ME" in code: raise ValueError("ValueError: mock engine: deliberately broken model")
    env = {"math": math, "pi": math.pi}
    for line in code.split("\n"):
        m = re.match(r"^([A-Z][A-Z0-9_]*)\s*=\s*([^#]+)", line)
        if m:
            try: env[m.group(1)] = eval(m.group(2), {"__builtins__": {}}, env)
            except Exception: pass
    g = lambda *ks, d=40.0: next((float(env[k]) for k in ks if k in env), d)
    W, D, H = g("WIDTH", "LENGTH", "DIAMETER", "SIZE"), g("DEPTH", "LENGTH", "WIDTH", "DIAMETER", "SIZE"), g("HEIGHT", "SIZE", d=30.0)
    if "DIAMETER" in env and "WIDTH" not in env: W = D = float(env["DIAMETER"])
    if "WIDTH" in env and "DEPTH" not in env and "LENGTH" not in env: D = W
    parts = []
    if re.search(r"^parts\s*=", code, re.M):
        s = H * 0.6
        parts = [("base", (-W/2, -D/2, 0, W/2, D/2, s)), ("lid", (-W/2, -D/2, s, W/2, D/2, H))]
        tris = sum([box_tris(*b) for _, b in parts], [])
    else:
        tris = box_tris(-W/2, -D/2, 0, W/2, D/2, H)
    files = {"model.stl": stl(tris), "model.step": b"ISO-10303-21;\nHEADER;\nMOCK;\n", "model.svg": b"<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 10 10'><rect width='10' height='10' fill='none' stroke='black'/></svg>"}
    pm = []
    for i, (n, b) in enumerate(parts, 1):
        files[f"part_{i}.stl"] = stl(box_tris(*b))
        pm.append({"name": n, "file": f"part_{i}.stl", "size": [b[3]-b[0], b[4]-b[1], b[5]-b[2]], "center": [0, 0, (b[2]+b[5])/2], "volume": (b[3]-b[0])*(b[4]-b[1])*(b[5]-b[2]), "valid": True})
    size = [W, D, H]
    meta = {"engine": "MOCK (not build123d)", "version": "mock", "units": "mm", "warnings": [], "files": {"stl": "model.stl", "step": "model.step", "svg": "model.svg"},
            "model": {"bbox_min": [-W/2, -D/2, 0], "bbox_max": [W/2, D/2, H], "size": size, "center": [0, 0, H/2], "volume": W*D*H, "area": 2*(W*D+D*H+W*H), "solids": 1, "valid": True}, "parts": pm}
    m = re.search(r"#\s*EXPECT:\s*(.+)", code)
    if m:
        tol = float((re.search(r"tol=([\d.]+)", m.group(1)) or [0, 0.2])[1]); ax = {}
        for k, i in (("x", 0), ("y", 1), ("z", 2)):
            mm = re.search(k + r"=([\d.]+)", m.group(1))
            if mm: ax[k] = {"want": float(mm.group(1)), "got": size[i], "ok": abs(size[i]-float(mm.group(1))) <= tol}
        meta["expect"] = {"tol": tol, "axes": ax, "ok": all(a["ok"] for a in ax.values())}
    return meta, files

WIPED = []
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, body, ct="application/json"):
        if isinstance(body, str): body = body.encode()
        self.send_response(code); self.send_header("Content-Type", ct); self.send_header("Content-Length", str(len(body))); self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)
    def body(self):
        n = int(self.headers.get("Content-Length") or 0); return json.loads(self.rfile.read(n) or b"{}")
    def do_GET(self): self.route("GET")
    def do_POST(self): self.route("POST")
    def route(self, m):
        u = urllib.parse.urlparse(self.path); p = u.path; q = urllib.parse.parse_qs(u.query)
        LOG.append((m, p))
        if p == "/":
            return self.send(200, open(HTML, "rb").read(), "text/html; charset=utf-8")
        if p == "/ddg":
            qq = q.get("q", ["x"])[0]; dims = [(800,500),(600,900),(1000,400),(700,700),(900,600),(500,800),(1200,800)]
            res = [{"image": "https://mock.img/%d/%d/%d.svg" % (w, h, i), "thumbnail": "https://mock.img/%d/%d/%d.svg" % (w//2, h//2, i), "title": "%s photo %d" % (qq, i), "url": "https://example.org/%d" % i, "width": w, "height": h} for i, (w, h) in enumerate(dims * 2)]
            res.append(dict(res[0]))   # an exact duplicate, which rankDedupe must remove
            return self.send(200, json.dumps({"results": res}))
        if p.startswith("/osiris/cctv"):
            cams = [{"name": "Plaza Mayor %d" % i, "city": "Madrid", "country": "Spain", "lat": 40.4 + i/100, "lng": -3.7, "feed_url": "https://mock.img/%d/%d/%d.svg" % (1280, 720, 20+i)} for i in range(6)]
            cams[2]["feed_url"] = "https://mock.img/dead/0/0.svg"
            return self.send(200, json.dumps({"cameras": cams}))
        if p == "/wipe" and m == "POST":
            if self.body().get("confirm") != "ERASE": return self.send(400, "no")
            STATE.clear(); FILES.clear(); WIPED.append(1); return self.send(200, json.dumps({"ok": True}))
        if p.startswith("/docs/"):
            return self.send(200, "# Mock doc\n\nThis is **%s**.\n" % p[6:], "text/markdown; charset=utf-8")
        if p == "/cad/status": return self.send(200, json.dumps({"ok": True, "detail": "mock engine (tests only)"}))
        if p == "/cad/build":
            try:
                meta, files = build(self.body().get("code", ""))
                return self.send(200, json.dumps({"meta": meta, "files": {k: base64.b64encode(v).decode() for k, v in files.items()}}))
            except Exception as e:
                return self.send(422, str(e), "text/plain")
        if p == "/state":
            if m == "POST": STATE.update(self.body()); return self.send(200, "{}")
            return self.send(200, json.dumps(STATE))
        if p == "/save" and m == "POST":
            j = self.body(); name = re.sub(r"[^\w .-]", "_", j.get("name", ""))
            if not name or name.startswith("."): return self.send(502, "bad")
            FILES.setdefault(j["project"], {})[name] = base64.b64decode(j["b64"]) if j.get("b64") else j.get("text", "").encode()
            return self.send(200, json.dumps({"ok": True, "name": name, "path": "vega_projects/%s/%s" % (j["project"], name)}))
        if p == "/files":
            d = FILES.get(q.get("project", [""])[0], {})
            return self.send(200, json.dumps({"files": [{"name": k, "size": len(v), "time": "2026-12-21T00:00:00Z"} for k, v in d.items()]}))
        if p == "/file":
            d = FILES.get(q.get("project", [""])[0], {}); n = q.get("name", [""])[0]
            return self.send(200, d[n], "application/octet-stream") if n in d else self.send(404, "nf")
        if p == "/delete" and m == "POST":
            j = self.body(); FILES.get(j.get("project"), {}).pop(j.get("name"), None); return self.send(200, '{"ok":true}')
        return self.send(404, "{}")

def serve(port=8799):
    s = http.server.ThreadingHTTPServer(("127.0.0.1", port), H); return s

if __name__ == "__main__":
    serve(int(sys.argv[1]) if len(sys.argv) > 1 else 8799).serve_forever()
