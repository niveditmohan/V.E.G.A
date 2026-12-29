from flow import *
import sys
# responsive + reduced motion + no launcher (file://) preview-engine honesty
for (w,h,red) in [(1024,640,False),(820,900,False),(390,800,False),(1440,900,True)]:
    f=Flow(w,h,red); pg=f.pg
    tag=f"{w}x{h}{'r' if red else ''}"
    f.say("help me create a project that demonstrates how a small DC motor starts when I press a button",2500)
    f.shot("f4_ws_"+tag)
    bad=pg.evaluate("""[...document.querySelectorAll('#ws .hp')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&(r.left<-1||r.right>innerWidth+1)}).length""")
    f.ok(f"{tag}: workspace panels inside viewport", bad==0 or w<=900, f"{bad} (narrow layouts scroll the panel strip sideways by design)")
    ov=pg.evaluate("document.documentElement.scrollWidth>innerWidth+1")
    f.ok(f"{tag}: no horizontal page scroll", not ov)
    for t in ("overview","cad","map"):
        pg.evaluate("t=>showProject(t,$('vw').hidden)",t); pg.wait_for_timeout(2500)
        f.shot(f"f4_{t}_{tag}")
        ov=pg.evaluate("(()=>{const b=$('vb');return b.scrollWidth>b.clientWidth+2})()")
        f.ok(f"{tag}: {t} no horizontal overflow", not ov)
    f.done()
