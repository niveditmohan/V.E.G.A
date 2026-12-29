"""First run, consent, honorific, privacy toggles, export and erase."""
import sys, os, json, threading, re
sys.path.insert(0, os.path.dirname(__file__))
from playwright.sync_api import sync_playwright
import mock_server
srv = mock_server.serve(8798); threading.Thread(target=srv.serve_forever, daemon=True).start()
res = []
def ok(n, c, i=""): res.append(bool(c)); print(("PASS " if c else "FAIL ") + n, i)
calls = []
pw = sync_playwright().start()
b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
ctx = b.new_context(viewport={"width": 1280, "height": 860}, accept_downloads=True, locale="en-GB")
pg = ctx.new_page(); errs = []
pg.on("pageerror", lambda e: errs.append(str(e)))
def route(r):
    u = r.request.url
    if u.startswith("http://127.0.0.1:8798") or u.startswith(("data:", "blob:")): return r.continue_()
    calls.append(u)
    if "generativelanguage" in u:
        return r.fulfill(status=200, content_type="text/event-stream", body='data: {"candidates":[{"content":{"parts":[{"text":"Hello there. Ready."}]}}]}\n\n')
    return r.fulfill(status=200, body="{}", content_type="application/json")
pg.route("**/*", route)
pg.goto("http://127.0.0.1:8798/"); pg.wait_for_timeout(600)
ok("no personal name in a fresh install", "Nivedit" not in pg.content())
ok("title says Mark 9", "Mark 9" in pg.title() or pg.evaluate("document.body.innerText").upper().find("MARK 9") >= 0)
pg.click("#go"); pg.wait_for_timeout(3800)
ok("first run opens settings with welcome notice", pg.evaluate("getComputedStyle($('cfg')).display!=='none'") and pg.evaluate("!$('cwel').hidden"))
ok("language defaults from browser (en-GB)", pg.evaluate("cfg.lang")=="en-GB")
ok("location off by default", pg.evaluate("!$('cloc').checked && !locOn()"))
ok("unofficial sources off by default", pg.evaluate("!$('cunoff').checked && !unoffOn()"))
# cannot send without consent
pg.evaluate("window.send('hello')"); pg.wait_for_timeout(500)
ok("send blocked before consent (no AI call)", not any("generativelanguage" in u for u in calls))
# save without accepting
pg.fill("#ck", "test-key")
pg.click("#cs"); pg.wait_for_timeout(300)
ok("save refused without accepting terms", pg.evaluate("!consented()"))
pg.check("#cok"); pg.fill("#cn", "Asha"); pg.select_option("#chn", "maam")
pg.click("#cs"); pg.wait_for_timeout(800)
ok("consent stored after accept", pg.evaluate("consented()") and pg.evaluate("localStorage.getItem('vega_consent')")=='"2026-12-28"')
ok("honorific rewrites 'sir' to ma'am", pg.evaluate("hon('Good evening, sir.')").lower().find("ma'am") >= 0 or pg.evaluate("hon('Good evening, sir.')").lower().find("maam") >= 0)
pg.evaluate("window.send('hello')"); pg.wait_for_timeout(2000)
ok("chat works after consent", pg.evaluate("/Ready/.test($('log').innerText)"))
ok("no IP-geolocation call", not any("ipapi" in u for u in calls))
ok("no unofficial-source call while off", not any("duckduckgo" in u or "piped" in u or "invidious" in u for u in calls))
srv_calls = [p for (_m, p) in mock_server.LOG]
ok("DDG launcher route not called while unofficial is off", "/ddg" not in srv_calls)
# state mirrored to launcher must not contain the key
pg.wait_for_timeout(1500)
st = json.dumps(mock_server.STATE)
ok("API key never mirrored to launcher state", "test-key" not in st)
# legal viewer
pg.evaluate("openCfg()"); pg.wait_for_timeout(300)
pg.click("#cdp"); pg.wait_for_timeout(600)
ok("privacy notice opens in viewer", pg.evaluate("!$('vw').hidden && /Mock doc/.test($('vb').innerText)"))
pg.keyboard.press("Escape"); pg.wait_for_timeout(600)
# export
pg.evaluate("openCfg()")
with pg.expect_download() as d: pg.click("#cexp")
data = open(d.value.path()).read()
ok("export downloaded without API key", '"settings"' in data and "test-key" not in data)
# history opt-out
pg.evaluate("openCfg()"); pg.uncheck("#chist"); pg.click("#cs"); pg.wait_for_timeout(500)
pg.evaluate("window.send('another one')"); pg.wait_for_timeout(1800)
ok("history not persisted when opted out", pg.evaluate("(JSON.parse(localStorage.getItem('vega_hist')||'[]')).length")==0)
# erase
pg.evaluate("openCfg()")
pg.on("dialog", lambda dlg: dlg.accept())
pg.click("#cwipe"); pg.wait_for_timeout(1800)
ok("launcher /wipe called", mock_server.WIPED)
ok("saved key, name and consent gone from browser storage", pg.evaluate("(localStorage.getItem('vega_consent')===null) && !/test-key|Asha/.test(JSON.stringify(Object.entries(localStorage)))"))
ok("back to first-run after erase", pg.evaluate("!consented()"))
ok("no page errors", not errs, errs[:2])
b.close(); pw.stop()
print("ALL OK" if all(res) else "SOME FAILED")
