from flow import *
import mock_server
f = Flow(); pg = f.pg
dims = lambda: pg.evaluate("ST.cur&&ST.cur.meta?ST.cur.meta.size.map(Number):null")
nver = lambda: pg.evaluate("curProj.cad.versions.length")
def wait_idle(ms=6000):
    pg.wait_for_function("!ST.busy", timeout=ms); pg.wait_for_timeout(500)
f.say("help me create a project that demonstrates how a small DC motor starts when I press a button", 2500)
pg.evaluate("showProject('cad',true)"); pg.wait_for_timeout(2500); wait_idle()
f.shot("f3_cad1")
f.ok("model built, 60x40x30", dims()==[60,40,30], str(dims()))
f.ok("validation: all checks ok", pg.evaluate("checksOk(ST.cur.checks)"))
f.ok("viewport backend", pg.evaluate("ST.view.gl?'webgl':'soft'") in ("webgl","soft"), pg.evaluate("ST.view.gl?'webgl':'soft'"))
# param edit without LLM
asks0 = pg.evaluate("window.__asks.length")
f.say("increase the width by 10 mm", 1500); wait_idle()
f.ok("edit: width 70 measured", dims()[0]==70, str(dims()))
f.ok("edit: no LLM call (deterministic)", pg.evaluate("window.__asks.length")==asks0)
f.ok("versions=2", nver()==2, str(nver()))
f.shot("f3_cad2")
f.say("undo", 1500); wait_idle()
f.ok("undo: back to 60", dims()[0]==60, str(dims()))
f.say("redo", 1500); wait_idle()
f.ok("redo: 70", dims()[0]==70, str(dims()))
# LLM edit
f.say("round the corners", 2500); wait_idle(); d_after_llm=dims()
f.ok("llm edit adds version", nver()==3, str(nver()))
# failing edit
v=nver(); d_before=dims()
f.say("breakme make the walls thinner", 4000); wait_idle(9000)
f.ok("failed edit keeps last valid version", nver()==v and dims()==d_before, f"{nver()} {dims()}")
f.ok("failure reported in viewport/ui", pg.evaluate("/could not|couldn't|failed|invalid|kept|previous/i.test(document.getElementById('toasts').innerText)"))
f.shot("f3_fail")
# voice commands = real viewport actions
def cam(): return pg.evaluate("JSON.stringify({d:ST.view.cam.dist,u:ST.view.cam.u,f:ST.view.cam.f,mode:ST.view.S.mode,spin:ST.view.S.spin})")
c0=json.loads(cam()); f.say("show the top", 1200); c1=json.loads(cam())
f.ok("voice: top view changes camera", c1["f"]!=c0["f"], str(c1["f"]))
f.ok("voice: top view looks down", abs(abs(c1["f"][2])-1)<0.05, str(c1["f"]))
f.say("zoom in", 1200); c2=json.loads(cam()); f.ok("voice: zoom in", c2["d"]<c1["d"], f'{c1["d"]:.1f}->{c2["d"]:.1f}')
f.say("rotate the model", 1200); f.ok("voice: rotate starts spin", json.loads(cam())["spin"]>0)
f.say("stop rotating", 1200); f.ok("voice: stop rotating", json.loads(cam())["spin"]==0)
pg.evaluate("ST.view.view('iso')"); pg.wait_for_timeout(600); c3=json.loads(cam()); f.say("turn it around", 1500); c4=json.loads(cam()); f.ok("voice: turn around (camera moves)", c4["f"]!=c3["f"], f"{c3['f']} -> {c4['f']}")
f.say("show the wireframe", 800); f.ok("voice: wireframe", json.loads(cam())["mode"]=="wire", json.loads(cam())["mode"])
f.say("solid view", 800)
f.say("show the front", 1000); f.say("fit to view", 1000)
# mouse orbit through pole (free 360)
box = pg.locator("#s_cv").bounding_box() if pg.locator("#s_cv").count() else pg.locator("canvas.cvb").bounding_box()
cx, cy = box["x"]+box["width"]/2, box["y"]+box["height"]/2
pg.mouse.move(cx, cy); pg.mouse.down(); pg.mouse.move(cx, cy+260, steps=12); pg.mouse.move(cx, cy+520, steps=12); pg.mouse.up(); pg.wait_for_timeout(300)
uz = pg.evaluate("ST.view.cam.u[2]")
f.ok("mouse orbit passes over the pole (up flips)", uz < 0, f"up.z={uz:.2f}")
pg.mouse.wheel(0, -400); pg.wait_for_timeout(300)
f.say("show the iso view", 900)
f.shot("f3_cad3")
# exports
for k in ("step","stl","svg","py","json"):
    pg.evaluate("k=>exportAs(k)", k); pg.wait_for_timeout(600)
files = mock_server.FILES.get(pg.evaluate("pid(curProj)"), {})
f.ok("exports saved to project", {"step","stl","svg","py","json"} <= {n.split(".")[-1] for n in files}, str(sorted(files)))
stl = next((v for n,v in files.items() if n.endswith(".stl")), b"")
import struct
tri = struct.unpack("<I", stl[80:84])[0] if stl else 0
f.ok("exported STL is the displayed model", tri==12, f"{tri} triangles")
f.ok("export records in project", pg.evaluate("curProj.exports.length")>=5, str(pg.evaluate("curProj.exports.length")))
# persistence
pid_ = pg.evaluate("pid(curProj)")
pg.reload(); pg.wait_for_timeout(1000); pg.click("#go"); pg.wait_for_timeout(3000); pg.evaluate(INIT); pg.evaluate("window.__PROJ=null")
f.ok("projects restored after reload", pg.evaluate("projs.length")==1 and pg.evaluate("curProj.cad.versions.length")>=3)
n=pg.evaluate("document.querySelectorAll('#ws .hp').length"); f.ok("panels restored around orb", n>=3, str(n))
pg.evaluate("showProject('cad',true)"); pg.wait_for_timeout(3000)
try: wait_idle()
except Exception as e: print("idle wait", e)
f.ok("saved model rebuilt on reopen", dims()==d_after_llm, str(dims()))
f.shot("f3_reopen")
# sandbox standalone model
nv0=nver(); f.say("make a 3D model of a cube 40 mm", 4000)
try: wait_idle()
except Exception: pass
f.ok("studio: new-design request creates a new design", pg.evaluate("window.__asks.slice(-1)[0][1]").startswith("Create this object"), pg.evaluate("window.__asks.slice(-1)[0][1]")); f.ok("new version added", nver()==nv0+1, f"{nv0}->{nver()}")
f.shot("f3_sandbox")
f.done()
