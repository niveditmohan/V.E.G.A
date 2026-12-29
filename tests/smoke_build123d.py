"""Run AFTER setup_cad.bat. Uses the REAL build123d: builds a 40x30x20 box, checks the measured size, and confirms
STL/STEP/SVG files are written by cad_runner.py.   python tests/smoke_build123d.py"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from test_cad_runner import run
CODE = "# EXPECT: x=40 y=30 z=20\nfrom build123d import *\nresult = Box(40,30,20)\nparts = {'body': result}\n"
p, meta, out = run(CODE, real=True)
if p.returncode: sys.exit("FAILED: " + p.stderr)
print("build123d", meta["version"], "size", meta["model"]["size"], "valid", meta["model"]["valid"], "expect ok", meta["expect"]["ok"])
print("files:", sorted(os.listdir(out))); print("warnings:", meta["warnings"] or "none")
assert meta["expect"]["ok"] and "step" in meta["files"] and "stl" in meta["files"]
print("OK")

# Second case: the idioms Vega's prompt teaches (hollow shell, Pos(), subtraction, filleted vertical edges, parts dict).
# If this fails on your install, the prompt in VEGA.html (CADSYS2) uses an API your build123d version does not have.
ENCL = """# EXPECT: x=60 y=40 z=30 tol=0.2
from build123d import *
WIDTH, DEPTH, HEIGHT, WALL, R = 60, 40, 30, 2.5, 3
outer = Box(WIDTH, DEPTH, HEIGHT, align=(Align.CENTER, Align.CENTER, Align.MIN))
outer = fillet(outer.edges().filter_by(Axis.Z), R)
inner = Pos(0, 0, WALL) * Box(WIDTH - 2*WALL, DEPTH - 2*WALL, HEIGHT, align=(Align.CENTER, Align.CENTER, Align.MIN))
result = outer - inner
parts = {'shell': result}
"""
p, meta, out = run(ENCL, real=True)
if p.returncode: sys.exit("ENCLOSURE CASE FAILED: " + p.stderr)
print("enclosure size", meta["model"]["size"], "valid", meta["model"]["valid"], "solids", meta["model"]["solids"], "expect ok", meta["expect"]["ok"], "warnings", meta["warnings"] or "none")
assert meta["expect"]["ok"] and meta["model"]["valid"]
print("OK (enclosure)")
