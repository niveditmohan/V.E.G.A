# TEST DOUBLE ONLY. Mimics the small slice of build123d that cad_runner.py touches, so the runner's own
# control flow (allow-list, metrics, EXPECT check, part export, error handling) can be unit tested
# on machines without OpenCascade. It proves nothing about real build123d; see smoke_build123d.py for that.
__version__ = "stub"
class V:
    def __init__(s, x, y, z): s.X, s.Y, s.Z = x, y, z
class BB:
    def __init__(s, mn, mx): s.min, s.max = V(*mn), V(*mx); s.size = V(*[b - a for a, b in zip(mn, mx)])
class Shape:
    def __init__(s, size, pos=(0, 0, 0), valid=True):
        s.sz, s.pos, s._valid = size, pos, valid
    def bounding_box(s):
        return BB([p - d / 2 for p, d in zip(s.pos, s.sz)], [p + d / 2 for p, d in zip(s.pos, s.sz)])
    @property
    def volume(s): return s.sz[0] * s.sz[1] * s.sz[2]
    @property
    def area(s): return 2 * (s.sz[0]*s.sz[1] + s.sz[1]*s.sz[2] + s.sz[0]*s.sz[2])
    @property
    def is_valid(s): return s._valid
    def solids(s): return [s]
    def project_to_viewport(s, *a, **k): raise RuntimeError("stub has no projection")
    def __rmul__(s, other): return Shape(s.sz, other.p, s._valid)
class Pos:
    def __init__(s, x=0, y=0, z=0): s.p = (x, y, z)
    def __mul__(s, shape): return Shape(shape.sz, s.p, shape._valid)
def Box(l, w, h): return Shape((l, w, h))
def Cylinder(r, h): return Shape((2 * r, 2 * r, h))
class Compound(Shape):
    def __init__(s, children=()): super().__init__(children[0].sz if children else (0, 0, 0))
class ShapeList(list): pass
class ExportSVG:
    def __init__(*a, **k): pass
class LineType: ISO_DOT = 1
class Unit: MM = 1
def export_stl(shape, path, **k): open(path, "wb").write(b"stl" * 10)
def export_step(shape, path, **k): open(path, "w").write("ISO-10303-21;")
