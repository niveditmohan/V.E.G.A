from flow import *
f = Flow(); pg = f.pg
f.say("help me create a project that demonstrates how a small DC motor starts when I press a button", 2500)
f.shot("f1_ws")
n = pg.evaluate("document.querySelectorAll('#ws .hp').length")
f.ok("panels around orb", n >= 3, f"{n} panels")
f.ok("project saved", pg.evaluate("JSON.parse(localStorage.getItem('vega_projs')||'[]').length")==1)
f.ok("viewer closed on create", pg.evaluate("document.getElementById('vw').hidden"))
# lines
f.ok("connection lines", pg.evaluate("document.querySelectorAll('#wsl line, #wsl path').length")>=3)
# every panel inside viewport
bad = pg.evaluate("""[...document.querySelectorAll('#ws .hp')].filter(e=>{const r=e.getBoundingClientRect();return r.left<-1||r.top<-1||r.right>innerWidth+1||r.bottom>innerHeight+1}).length""")
f.ok("panels inside viewport", bad==0, str(bad))
for tab in ["overview","plan","parts","files","ideas","map","visual","schematic","memory"]:
    pg.evaluate("t=>showProject(t,$('vw').hidden)", tab); pg.wait_for_timeout(1400 if tab not in("visual","schematic") else 2500)
    f.shot("f1_"+tab)
    f.ok("tab "+tab, pg.evaluate("document.getElementById('vb').innerText.length")>30, tab)
f.done()
