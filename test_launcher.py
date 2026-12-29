"""Security/behaviour tests for start_vega.py (real server on a random port, temp data dir, stub CAD engine)."""
import base64, http.client, json, os, sys, tempfile, threading, unittest
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)
DATA = tempfile.mkdtemp(prefix="vega_test_")
os.environ["VEGA_DATA"] = DATA
os.environ["VEGA_CAD_PYTHONPATH"] = os.path.join(ROOT, "tests", "stub")
import start_vega


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = start_vega.make_server(0); start_vega.PORT = cls.srv.server_address[1]; cls.port = start_vega.PORT
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls): cls.srv.shutdown()

    def req(self, method, path, body=None, headers=None, host=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        h = {"Host": host or f"127.0.0.1:{self.port}"}; h.update(headers or {})
        if body is not None: body = json.dumps(body); h["Content-Type"] = "application/json"
        c.putrequest(method, path, skip_host=True); [c.putheader(k, v) for k, v in h.items()]
        c.putheader("Content-Length", str(len(body.encode()) if body else 0)); c.endheaders(body.encode() if body else None)
        r = c.getresponse(); d = r.read(); return r.status, d

    def test_page_and_docs(self):
        s, d = self.req("GET", "/"); self.assertEqual(s, 200); self.assertIn(b"V.E.G.A.", d)
        for n in ("privacy", "terms", "notices", "license"):
            s, d = self.req("GET", "/docs/" + n); self.assertEqual(s, 200, n); self.assertGreater(len(d), 200)
        self.assertEqual(self.req("GET", "/docs/..%2f..%2fetc%2fpasswd")[0], 404)

    def test_other_websites_and_rebinding_blocked(self):
        self.assertEqual(self.req("POST", "/state", {"a": 1}, {"Origin": "https://evil.example"})[0], 403)
        self.assertEqual(self.req("GET", "/state", None, {"Sec-Fetch-Site": "cross-site"})[0], 403)
        self.assertEqual(self.req("GET", "/state", None, None, host="evil.example:%d" % self.port)[0], 403)
        self.assertEqual(self.req("POST", "/state", {"ok": 1}, {"Origin": f"http://localhost:{self.port}"})[0], 200)

    def test_state_roundtrip_and_wipe(self):
        self.req("POST", "/state", {"hist": ["x"]}); s, d = self.req("GET", "/state"); self.assertEqual(json.loads(d)["hist"], ["x"])
        self.assertTrue(os.path.exists(os.path.join(DATA, "vega_state.json")))
        self.assertEqual(self.req("POST", "/wipe", {"confirm": "no"})[0], 400)
        self.assertTrue(os.path.exists(os.path.join(DATA, "vega_state.json")))
        self.assertEqual(self.req("POST", "/wipe", {"confirm": "ERASE"})[0], 200)
        self.assertFalse(os.path.exists(DATA)); self.assertEqual(json.loads(self.req("GET", "/state")[1]), {})

    def test_files_are_scoped(self):
        s, d = self.req("POST", "/save", {"project": "p1", "name": "a.txt", "text": "hi"}); self.assertEqual(s, 200)
        s, d = self.req("POST", "/save", {"project": "p1", "name": "../../escape.txt", "text": "x"}); self.assertEqual(s, 502)   # leading dot after sanitising: refused
        s, d = self.req("POST", "/save", {"project": "p1", "name": "sub/../../escape.txt", "text": "x"}); self.assertEqual(s, 200)
        self.assertEqual(json.loads(d)["name"], "sub_.._.._escape.txt")    # sanitised, stays inside
        self.assertEqual(self.req("POST", "/save", {"project": "p1", "name": ".hidden", "text": "x"})[0], 502)
        self.assertEqual(self.req("POST", "/save", {"project": "../../x", "name": "f", "text": "x"})[0], 200)   # id sanitised to 'x'
        self.assertTrue(os.path.exists(os.path.join(DATA, "projects", "x", "f")))
        self.assertFalse(os.path.exists(os.path.join(DATA, "escape.txt")))
        self.assertEqual(self.req("GET", "/file?project=p1&name=..%2f..%2fvega_state.json")[0], 404)
        s, d = self.req("GET", "/files?project=p1"); self.assertIn("a.txt", [f["name"] for f in json.loads(d)["files"]])
        self.assertEqual(self.req("GET", "/file?project=p1&name=a.txt")[1], b"hi")
        self.assertEqual(self.req("POST", "/delete", {"project": "p1", "name": "a.txt"})[0], 200)
        self.assertEqual(self.req("GET", "/file?project=p1&name=a.txt")[0], 404)

    def test_fetch_blocks_private_addresses(self):
        for u in ("http://127.0.0.1:1/", "http://localhost/", "http://169.254.169.254/latest/meta-data/", "http://10.0.0.1/", "file:///etc/passwd", "http://[::1]/"):
            self.assertEqual(self.req("GET", "/fetch?u=" + u.replace(":", "%3A").replace("/", "%2F"))[0], 403, u)

    def test_cad_build_with_stub_engine(self):
        s, d = self.req("POST", "/cad/build", {"code": "# EXPECT: x=40 y=30 z=20\nfrom build123d import *\nresult = Box(40,30,20)\n"})
        self.assertEqual(s, 200, d[:300]); j = json.loads(d); self.assertEqual([round(x) for x in j["meta"]["model"]["size"]], [40, 30, 20]); self.assertIn("model.stl", j["files"])
        s, d = self.req("POST", "/cad/build", {"code": "import os\nresult=1\n"}); self.assertEqual(s, 422); self.assertIn(b"import not allowed", d)
        import time
        for _ in range(30):
            if not os.listdir(os.path.join(DATA, "tmp")): break
            time.sleep(0.1)
        self.assertEqual(os.listdir(os.path.join(DATA, "tmp")), [])     # temp jobs cleaned up


if __name__ == "__main__": unittest.main()
