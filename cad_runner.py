# Vega CAD runner: executes LLM-written build123d code and writes validated exports.
#
#   python cad_runner.py code.py OUT_DIR      -> OUT_DIR/model.stl, model.step, model.svg (best effort),
#                                                 OUT_DIR/part_N.stl (one per named part), OUT_DIR/meta.json
#   python cad_runner.py code.py out.stl      -> legacy mode: writes only the STL
#
# Contract for the generated code:
#   * assign the final shape to `result`
#   * optionally define `parts = {"name": shape, ...}` so the viewer can select / explode components
#   * optionally declare the expected overall size on a comment line:  # EXPECT: x=40 y=30 z=20 tol=0.1
#
# SECURITY NOTE: the AST allow-list below blocks imports, file access, reflection and build123d's
# export/import helpers. It is a best-effort guard for model-written code, NOT a hardened sandbox.
# The launcher also enforces a timeout, and the studio shows you the code that ran.
import ast, json, math, os, re, sys

ALLOWED_IMPORTS = {"build123d", "math", "typing"}
BANNED_NAMES = {"open", "exec", "eval", "compile", "__import__", "input", "globals", "locals", "vars",
                "setattr", "delattr", "getattr", "breakpoint", "exit", "quit", "Mesher", "ExportSVG",
                "ExportDXF", "ShapeList_export"}
BANNED_ATTR_PREFIXES = ("__", "export_", "import_", "write", "read")


def check(src):
    tree = ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            for a in n.names:
                if a.name.split(".")[0] not in ALLOWED_IMPORTS:
                    raise ValueError("import not allowed: " + a.name)
        elif isinstance(n, ast.ImportFrom):
            if (n.module or "").split(".")[0] not in ALLOWED_IMPORTS:
                raise ValueError("import not allowed: " + str(n.module))
        elif isinstance(n, ast.Name) and (n.id in BANNED_NAMES or n.id.startswith(("export_", "import_"))):
            raise ValueError("name not allowed: " + n.id)
        elif isinstance(n, ast.Attribute) and n.attr.startswith(BANNED_ATTR_PREFIXES):
            raise ValueError("attribute not allowed: " + n.attr)


def _call_or_value(v):
    return v() if callable(v) else v


def _to_shape(obj):
    """Accept a Shape, a builder (.part / .sketch / .line), or a list of shapes."""
    from build123d import Compound
    if obj is None:
        return None
    if isinstance(obj, (list, tuple)):
        return Compound(children=[_to_shape(o) for o in obj])
    for attr in ("part",):
        inner = getattr(obj, attr, None)
        if inner is not None and not callable(inner):
            return inner
    return obj


def _vec(v):
    return [round(float(v.X), 4), round(float(v.Y), 4), round(float(v.Z), 4)]


def measure(shape):
    bb = shape.bounding_box()
    size = [float(bb.size.X), float(bb.size.Y), float(bb.size.Z)]
    info = {
        "bbox_min": _vec(bb.min), "bbox_max": _vec(bb.max),
        "size": [round(s, 4) for s in size],
        "center": [round((a + b) / 2, 4) for a, b in zip(_vec(bb.min), _vec(bb.max))],
    }
    try:
        info["volume"] = round(float(shape.volume), 3)
    except Exception:
        info["volume"] = None
    try:
        info["area"] = round(float(shape.area), 3)
    except Exception:
        info["area"] = None
    try:
        info["solids"] = len(shape.solids())
    except Exception:
        info["solids"] = None
    try:
        info["valid"] = bool(_call_or_value(shape.is_valid))
    except Exception:
        info["valid"] = None
    return info


def parse_expect(src):
    m = re.search(r"^\s*#\s*EXPECT:\s*(.+)$", src, re.M | re.I)
    if not m:
        return None
    vals = dict((k.lower(), float(v)) for k, v in re.findall(r"([a-zA-Z]+)\s*=\s*(-?\d+(?:\.\d+)?)", m.group(1)))
    return {"x": vals.get("x"), "y": vals.get("y"), "z": vals.get("z"), "tol": vals.get("tol", 0.1)}


def check_expect(exp, size):
    if not exp:
        return None
    out = {"tol": exp["tol"], "axes": {}, "ok": True}
    for i, ax in enumerate("xyz"):
        want = exp.get(ax)
        if want is None:
            continue
        got = size[i]
        ok = abs(got - want) <= exp["tol"]
        out["axes"][ax] = {"want": want, "got": round(got, 4), "ok": ok}
        out["ok"] = out["ok"] and ok
    return out


def write_svg(shape, path, size):
    """Three-view technical drawing. Best effort: any failure is reported, never fatal."""
    from build123d import ExportSVG, LineType, Pos, ShapeList, Unit
    d = max(size) * 4 or 100.0
    gap = max(size) * 0.25 + 5
    views = [  # name, viewport origin, up, page offset (x, y)
        ("front", (0, -d, 0), (0, 0, 1), (0.0, 0.0)),
        ("top", (0, 0, d), (0, 1, 0), (0.0, size[2] / 2 + size[1] / 2 + gap)),
        ("right", (d, 0, 0), (0, 0, 1), (size[0] / 2 + size[1] / 2 + gap, 0.0)),
    ]
    vis, hid = [], []
    for _name, origin, up, (dx, dy) in views:
        v, h = shape.project_to_viewport(origin, up, look_at=(0, 0, 0))
        vis += [Pos(dx, dy, 0) * e for e in v]
        hid += [Pos(dx, dy, 0) * e for e in h]
    ex = ExportSVG(unit=Unit.MM, line_weight=0.25)
    ex.add_layer("Visible")
    ex.add_layer("Hidden", line_color=(99, 99, 99), line_type=LineType.ISO_DOT)
    ex.add_shape(ShapeList(vis), layer="Visible")
    ex.add_shape(ShapeList(hid), layer="Hidden")
    ex.write(path)


def run(code_path, out):
    src = open(code_path, encoding="utf-8").read()
    check(src)
    ns = {}
    exec(compile(src, "model.py", "exec"), ns)
    res = _to_shape(ns.get("result"))
    if res is None:
        raise ValueError("The code must assign the final shape to a variable named result")

    import build123d
    from build123d import export_step, export_stl

    legacy = out.lower().endswith(".stl")
    if legacy:
        export_stl(res, out, tolerance=0.05, angular_tolerance=0.2)
        return
    os.makedirs(out, exist_ok=True)
    meta = {"engine": "build123d", "version": getattr(build123d, "__version__", "unknown"),
            "units": "mm", "warnings": [], "files": {}}

    info = measure(res)
    meta["model"] = info
    if info.get("valid") is False:
        meta["warnings"].append("The solid failed build123d's validity check (is_valid = False).")
    if info.get("solids") == 0:
        raise ValueError("The result contains no solid. Build it from 3D primitives (Box, Cylinder, ...).")
    if info.get("volume") is not None and info["volume"] <= 0:
        raise ValueError("The result has zero or negative volume.")
    if info.get("solids") and info["solids"] > 1:
        meta["warnings"].append("The result is %d separate solids (not fused into one body)." % info["solids"])
    if max(info["size"]) > 2000 or max(info["size"]) < 0.5:
        meta["warnings"].append("Overall size %s mm looks unusual; check the units." % info["size"])

    stl = os.path.join(out, "model.stl")
    export_stl(res, stl, tolerance=0.05, angular_tolerance=0.2)
    step = os.path.join(out, "model.step")
    export_step(res, step)
    for key, p in (("stl", stl), ("step", step)):
        if not (os.path.exists(p) and os.path.getsize(p) > 0):
            raise ValueError("Export failed: %s was not written." % key.upper())
        meta["files"][key] = os.path.basename(p)

    plist = []
    named = ns.get("parts")
    if isinstance(named, dict):
        for i, (name, shp) in enumerate(list(named.items())[:24]):
            try:
                s = _to_shape(shp)
                p = os.path.join(out, "part_%d.stl" % i)
                export_stl(s, p, tolerance=0.05, angular_tolerance=0.2)
                pm = measure(s)
                plist.append({"name": str(name)[:40], "file": os.path.basename(p), "size": pm["size"],
                              "center": pm["center"], "volume": pm["volume"], "valid": pm["valid"]})
            except Exception as e:  # a bad part must not kill the whole model
                meta["warnings"].append("Part %r skipped: %s" % (name, str(e)[:120]))
    meta["parts"] = plist

    exp = check_expect(parse_expect(src), info["size"])
    meta["expect"] = exp
    if exp and not exp["ok"]:
        meta["warnings"].append("Measured size differs from the declared # EXPECT dimensions.")

    try:
        svg = os.path.join(out, "model.svg")
        write_svg(res, svg, info["size"])
        if os.path.exists(svg) and os.path.getsize(svg) > 0:
            meta["files"]["svg"] = "model.svg"
    except Exception as e:
        meta["warnings"].append("2D drawing (SVG) was not produced: %s" % str(e)[:140])

    with open(os.path.join(out, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f)


def main():
    if len(sys.argv) != 3:
        raise ValueError("usage: cad_runner.py code.py OUT_DIR|out.stl")
    run(sys.argv[1], sys.argv[2])


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(type(e).__name__ + ": " + str(e)[:700], file=sys.stderr)
        sys.exit(1)
