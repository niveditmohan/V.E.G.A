import sys, json, re, time, threading, os
sys.path.insert(0, os.path.dirname(__file__))
from playwright.sync_api import sync_playwright
import mock_server

_SRV = None
SHOTS = "/tmp/claude-0/shots"; os.makedirs(SHOTS, exist_ok=True)
PROJ = {"title":"Tiny Propeller Motor","brief":"Build a safe 3 V circuit where a push-button starts a small DC motor with a propeller. It teaches how current makes a motor spin.",
 "how_it_works":"Pressing the button closes the circuit. Current flows from the battery through the motor. The motor's coil becomes an electromagnet. It is pushed by the permanent magnets. The commutator reverses current so rotation continues.",
 "ideas":[{"title":"Slide switch version","detail":"Use a latching slide switch instead of a button."},{"title":"Printed fan guard","detail":"A guard around the propeller."},{"title":"Speed control","detail":"Add a small potentiometer, verify ratings."},{"title":"Enclosure","detail":"Printed box with a button hole."}],
 "phases":[{"name":"Design","steps":["Pick motor","Choose battery"]},{"name":"Build","steps":["Wire circuit","Mount motor","Test"]},{"name":"Document","steps":["Photos","Write-up"]}],
 "parts":[{"name":"Tiny DC motor","qty":"1","spec":"1.5-3 V, ~0.2 A stall (verify)"},{"name":"Push button","qty":"1","spec":"momentary NO"},{"name":"Battery holder","qty":"1","spec":"2xAA"}],
 "next_steps":["Select motor","Sketch wiring","Print mount"],"visual_prompt":"small DC motor with propeller on a breadboard, clean technical illustration","cad_prompt":"A 60 x 40 x 30 mm enclosure for a push button and 2xAA holder.",
 "map":[{"id":"obj","label":"Objective","detail":"Show how a motor starts","parent":"root","status":"todo"},{"id":"mot","label":"Motor selection","detail":"Pick 3 V motor","parent":"root","status":"todo"},{"id":"pwr","label":"Power source","detail":"2xAA","parent":"root","status":"todo"},{"id":"ctl","label":"User controls","detail":"Push button","parent":"root","status":"todo"},{"id":"mnt","label":"Mounting","detail":"Printed bracket","parent":"root","status":"todo"},{"id":"enc","label":"Enclosure","detail":"Printed box","parent":"root","status":"todo"},{"id":"tst","label":"Testing","detail":"Check current","parent":"root","status":"todo"},{"id":"doc","label":"Documentation","detail":"Write-up","parent":"root","status":"todo"},{"id":"m2","label":"Motor ratings","detail":"Check stall current","parent":"mot","status":"todo"}]}
ENCL = """# TITLE: Electronics enclosure
# UNITS: mm
from build123d import *
WIDTH = 60        # outer width (mm)
DEPTH = 40        # outer depth (mm)
HEIGHT = 30       # outer height (mm)
WALL = 2.5        # wall thickness (mm)
# FEATURE: outer shell
shell = Box(WIDTH, DEPTH, HEIGHT)
# FEATURE: hollow it out
inner = Pos(0,0,WALL) * Box(WIDTH-2*WALL, DEPTH-2*WALL, HEIGHT)
# EXPECT: x=60 y=40 z=30 tol=0.2
result = shell - inner
"""
def mock_ask(system, user, json_=None):
    pass

INIT = r"""
window.__asks=[];
const _w=()=>{};
window.ask = async function(system,user,json){
  window.__asks.push([String(system).slice(0,40),String(user).slice(0,80)]);
  await new Promise(r=>setTimeout(r,60));
  const S=String(system),U=String(user);
  if(S.startsWith('You are a senior engineering project planner')) return JSON.stringify(window.__PROJ);
  if(S.startsWith('Return ONLY JSON {"ideas"')) return JSON.stringify({ideas:[{title:'Hall-sensor start',detail:'Start the motor with a magnet instead of a button.'},{title:'Timer start',detail:'A 555 timer starts it for 5 seconds (verify values).'},{title:'Gear train',detail:'Printed gears reduce speed.'}]});
  if(S.startsWith('You explain how things work')) return JSON.stringify({title:'How a DC motor works',summary:'A DC motor turns current into rotation using magnetic forces.',components:[{name:'Stator magnets',role:'Create a fixed field.'},{name:'Rotor coil',role:'Becomes an electromagnet.'},{name:'Commutator',role:'Reverses current each half turn.'},{name:'Brushes',role:'Carry current to the commutator.'}],steps:[{text:'Current flows through the coil.',src:[1]},{text:'The coil feels a force in the magnetic field.',src:[]},{text:'The commutator flips current so rotation continues.',src:[]}],ideas:[{title:'Build a mini fan',detail:'Low-voltage propeller.'}],diagram:'labelled motor cross-section'});
  if(S.startsWith('You draw clear technical illustrations')) return '<svg viewBox="0 0 900 540"><circle cx="450" cy="270" r="120" fill="none" stroke="#4df3ff"/><text x="450" y="270" fill="#e8fbff" text-anchor="middle">Rotor</text><script>alert(1)</script></svg>';
  if(S.startsWith('You write build123d')){ if(/breakme/.test(U)) return 'from build123d import *\nBREAK_ME = 1\nresult = Box(1,1,1)\n'; return window.__ENCL; }
  if(S.startsWith('You design simple 3D preview')) return JSON.stringify({title:'Preview',parts:[{name:'body',type:'box',size:[40,30,20],pos:[0,0,10],rot:[0,0,0]}]});
  return '{}';
};
"""

class Flow:
    def __init__(self, w=1440, h=900, reduced=False):
        self.errs = []; self.checks = []
        global _SRV
        if '_SRV' not in globals() or _SRV is None:
            _SRV = mock_server.serve(8799); threading.Thread(target=_SRV.serve_forever, daemon=True).start()
        self.srv = _SRV
        self.pw = sync_playwright().start()
        self.b = self.pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox","--use-gl=swiftshader","--enable-unsafe-swiftshader"])
        self.ctx = self.b.new_context(viewport={"width": w, "height": h}, reduced_motion="reduce" if reduced else "no-preference", accept_downloads=True)
        self.pg = self.ctx.new_page(); pg = self.pg
        pg.on("pageerror", lambda e: self.errs.append("PAGEERROR " + str(e)))
        pg.on("console", lambda m: self.errs.append("console.error: " + m.text) if m.type == "error" and "Failed to load resource" not in m.text else None)
        def route(r):
            u = r.request.url
            if u.startswith("http://127.0.0.1:8799") or u.startswith("data:") or u.startswith("blob:"): return r.continue_()
            m = re.match(r"https://mock\.img/(\d+)/(\d+)/(\d+)\.svg", u)
            if m:
                w_, h_, i = m.groups()
                return r.fulfill(status=200, content_type="image/svg+xml", body=f"<svg xmlns='http://www.w3.org/2000/svg' width='{w_}' height='{h_}' viewBox='0 0 {w_} {h_}'><rect width='100%' height='100%' fill='hsl({int(i)*37%360},50%,35%)'/><text x='50%' y='50%' fill='white' font-size='{int(h_)//6}' text-anchor='middle'>{i}</text></svg>")
            if "api.openverse.org" in u:
                return r.fulfill(status=200, content_type="application/json", body=json.dumps({"results":[{"thumbnail":"https://mock.img/300/200/%d.svg"%(50+i),"url":"https://mock.img/900/600/%d.svg"%(50+i),"title":"Openverse %d"%i,"width":900,"height":600,"license":"by","creator":"X","foreign_landing_url":"https://example.org/o%d"%i} for i in range(6)]}))
            if "flickr.com" in u: return r.fulfill(status=404, body="")
            if "commons.wikimedia.org" in u: return r.fulfill(status=200, content_type="application/json", body=json.dumps({"query":{"pages":{"1":{"title":"File:Motor cutaway.jpg","imageinfo":[{"url":"https://mock.img/1000/700/90.svg","thumburl":"https://mock.img/500/350/90.svg","width":1000,"height":700,"descriptionshorturl":"https://commons.wikimedia.org/wiki/File:x","extmetadata":{"LicenseShortName":{"value":"CC BY-SA 4.0"},"Artist":{"value":"A"}}}]}}}}))
            if "pollinations" in u:
                return r.fulfill(status=200, content_type="image/svg+xml", body="<svg xmlns='http://www.w3.org/2000/svg' width='1024' height='640' viewBox='0 0 1024 640'><rect width='100%' height='100%' fill='#123'/><circle cx='512' cy='320' r='140' fill='none' stroke='#4df' stroke-width='6'/></svg>")
            self.blocked = getattr(self, "blocked", []) + [u]
            return r.fulfill(status=200, body="{}", content_type="application/json")
        pg.route("**/*", route)
        pg.add_init_script("localStorage.setItem('vega_cfg', JSON.stringify({provider:'gemini',key:'test',name:'Tester',honor:'sir',model:'x',voice:'',rate:1,pitch:.9,lang:'en-US',say:'',yt:''}));localStorage.setItem('vega_consent','\"2026-12-28\"');localStorage.setItem('vega_loc','true');localStorage.setItem('vega_unoff','true');localStorage.setItem('vega_fx','\"full\"');localStorage.setItem('vega_panel','true')")
        pg.add_init_script("window.__PROJ=" + json.dumps(PROJ) + ";window.__ENCL=" + json.dumps(ENCL) + ";")
        pg.goto("http://127.0.0.1:8799/")
        pg.click("#go"); pg.wait_for_timeout(3000)
        pg.evaluate(INIT)
    def say(self, text, wait=1500):
        self.pg.evaluate("t=>{window.send(t)}", text); self.pg.wait_for_timeout(wait)
    def shot(self, name): self.pg.screenshot(path=f"{SHOTS}/{name}.png")
    def ok(self, name, cond, info=""):
        self.checks.append((name, bool(cond), info)); print(("PASS " if cond else "FAIL ") + name, info)
    def done(self):
        bad=self.pg.evaluate("[...document.querySelectorAll('#log .m')].map(e=>e.textContent).filter(t=>/couldn't finish|Request failed/.test(t))") if False else self.pg.evaluate("[...document.querySelectorAll('#log *')].filter(e=>!e.children.length).map(e=>e.textContent).filter(t=>/couldn't finish/.test(t))")
        for b in bad: print('CHATERR', b[:200])
        for e in self.errs: print("ERR", e[:300])
        print("blocked requests:", sorted(set(getattr(self, "blocked", [])))[:12])
        self.b.close(); self.pw.stop()
