"""Standalone test of the CAD viewport (parts/cadview.js): WebGL path and Canvas2D path, picking and camera maths."""
import sys, json
from playwright.sync_api import sync_playwright
HTML = """<!doctype html><meta charset=utf-8><style>body{margin:0;background:#06121c}#b{width:900px;height:560px;position:relative}canvas{position:absolute;left:0;top:0}</style>
<div id=b></div><script>const RM={matches:false};</script><script src="file:///home/claude/vega/parts/cadview.js"></script>
<script>
function box(x,y,z,w,d,h,name){const v=[[-w/2,-d/2,-h/2],[w/2,-d/2,-h/2],[w/2,d/2,-h/2],[-w/2,d/2,-h/2],[-w/2,-d/2,h/2],[w/2,-d/2,h/2],[w/2,d/2,h/2],[-w/2,d/2,h/2]],T=[];
 [[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[2,3,7],[2,7,6],[1,2,6],[1,6,5],[3,0,4],[3,4,7]].forEach(f=>f.forEach(i=>T.push(v[i][0]+x,v[i][1]+y,v[i][2]+z)));return{T:new Float32Array(T),name}}
const cyl=primMesh([{type:'cylinder',size:[8,30],pos:[0,0,25]}])[0];cyl.name='post';
const mesh=prepMesh([box(0,0,0,40,30,20,'base'),cyl]);
window.mesh=mesh;window.V=new CadView(document.getElementById('b'),{soft:location.hash==='#soft',noReveal:true});V.setMesh(mesh);
</script>"""
def run(soft, out):
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox","--use-gl=swiftshader","--enable-unsafe-swiftshader","--allow-file-access-from-files"])
        pg = b.new_page(viewport={"width": 920, "height": 580}); errs=[]
        pg.on("pageerror", lambda e: errs.append(str(e))); pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None)
        open("/tmp/claude-0/shots/h.html","w").write(HTML)
        pg.goto("file:///tmp/claude-0/shots/h.html"+("#soft" if soft else "")); pg.wait_for_timeout(600)
        info = pg.evaluate("({be:V.backend,tris:mesh.tris,size:mesh.size,pick:V.pick(450,280)})")
        pg.screenshot(path=out+"_iso.png")
        pg.evaluate("V.view('top',0);V.set('dim',true);V.set('mode','translucent')"); pg.wait_for_timeout(200); pg.screenshot(path=out+"_top.png")
        pg.evaluate("V.view('front',0);V.set('mode','solid');V.set('sec',{on:true,axis:1,pos:.5})"); pg.wait_for_timeout(200); pg.screenshot(path=out+"_sec.png")
        # orbit sign check: drag right -> front surface should move right (camera right vector rotates)
        res = pg.evaluate("""(()=>{V.set('sec',{on:false,axis:1,pos:.5});V.view('front',0);const p0=V.proj3([0,-15,0]);V.orbit(40,0);const p1=V.proj3([0,-15,0]);
          V.view('iso',0);V.orbit(0,400);const up=V.cam.u;return {dx:p1[0]-p0[0],afterFlipUpZ:up[2],ortho:Math.abs(V3.dot(V.cam.r,V.cam.u))+Math.abs(V3.dot(V.cam.r,V.cam.f))+Math.abs(V3.len(V.cam.f)-1)}})()""")
        b.close(); return errs, info, res
for soft, name in ((False,"/tmp/claude-0/shots/gl"),(True,"/tmp/claude-0/shots/soft")):
    print(name, run(soft,name))
