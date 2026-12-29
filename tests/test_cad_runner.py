import json, os, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
RUNNER = os.path.join(HERE, "..", "cad_runner.py")
def run(code, real=False):
    d = tempfile.mkdtemp(); src = os.path.join(d, "m.py"); out = os.path.join(d, "out")
    with open(src, "w") as f: f.write(code)
    env = dict(os.environ)
    if not real: env["PYTHONPATH"] = os.path.join(HERE, "stub")
    p = subprocess.run([sys.executable, RUNNER, src, out], capture_output=True, text=True, env=env, timeout=120)
    meta = json.load(open(os.path.join(out, "meta.json"))) if p.returncode == 0 else None
    return p, meta, out
class Guard(unittest.TestCase):
    def bad(self, code, frag):
        p, _, _ = run(code); self.assertNotEqual(p.returncode, 0, code); self.assertIn(frag, p.stderr)
    def test_blocks_os_import(self): self.bad("import os\nresult=None", "import not allowed")
    def test_blocks_open(self): self.bad("from build123d import *\nopen('x','w')\nresult=Box(1,1,1)", "name not allowed")
    def test_blocks_dunder(self): self.bad("from build123d import *\nx=().__class__\nresult=Box(1,1,1)", "attribute not allowed")
    def test_blocks_export_helpers(self): self.bad("from build123d import *\nexport_stl(Box(1,1,1),'C:/x.stl')\nresult=Box(1,1,1)", "name not allowed")
    def test_blocks_export_method(self): self.bad("from build123d import *\nb=Box(1,1,1)\nb.export_step('x')\nresult=b", "attribute not allowed")
    def test_requires_result(self): self.bad("from build123d import *\nx=Box(1,1,1)", "result")
class Flow(unittest.TestCase):
    CODE = "# TITLE: block\n# EXPECT: x=40 y=30 z=20 tol=0.1\nfrom build123d import *\nWIDTH = 40\nresult = Box(WIDTH,30,20)\nparts = {'body': result, 'cap': Pos(0,0,10)*Box(10,10,2)}\n"
    def test_exports_and_meta(self):
        p, meta, out = run(self.CODE); self.assertEqual(p.returncode, 0, p.stderr)
        for f in ("model.stl", "model.step", "part_0.stl", "part_1.stl", "meta.json"): self.assertTrue(os.path.exists(os.path.join(out, f)), f)
        self.assertEqual(meta["model"]["size"], [40.0, 30.0, 20.0]); self.assertTrue(meta["expect"]["ok"]); self.assertEqual(len(meta["parts"]), 2)
        self.assertTrue(any("SVG" in w for w in meta["warnings"]))  # stub cannot project: reported, not fatal
    def test_expect_mismatch_is_flagged(self):
        p, meta, _ = run(self.CODE.replace("WIDTH = 40", "WIDTH = 55")); self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(meta["expect"]["ok"]); self.assertFalse(meta["expect"]["axes"]["x"]["ok"])
        self.assertTrue(any("EXPECT" in w for w in meta["warnings"]))
    def test_invalid_solid_warns(self):
        p, meta, _ = run("from build123d import *\nb=Box(5,5,5)\nb._valid=False\nresult=b")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertFalse(meta["model"]["valid"]); self.assertTrue(any("validity" in w for w in meta["warnings"]))
    def test_legacy_stl_mode(self):
        d = tempfile.mkdtemp(); src = os.path.join(d, "m.py"); out = os.path.join(d, "o.stl"); pass
        with open(src, "w") as f: f.write("from build123d import *\nresult=Box(1,1,1)")
        p = subprocess.run([sys.executable, RUNNER, src, out], capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=os.path.join(HERE, "stub")))
        self.assertEqual(p.returncode, 0, p.stderr); self.assertTrue(os.path.exists(out))
if __name__ == "__main__": unittest.main(verbosity=2)
