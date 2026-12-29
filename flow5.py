from flow import *
f=Flow(); pg=f.pg
mode={"m":"ok"}
def gem(r):
    if mode["m"]=="ok":
        body='data: {"candidates":[{"content":{"parts":[{"text":"Good day, sir. All systems are nominal."}]}}]}\n\n'
        return r.fulfill(status=200,content_type="text/event-stream",body=body)
    return r.fulfill(status=429,content_type="application/json",body='{"error":{"message":"quota exceeded"}}')
pg.route("**/generativelanguage.googleapis.com/**", gem)
f.say("how are you today",2500)
f.ok("normal chat streams a reply", pg.evaluate("/nominal/.test($('log').innerText)"))
f.ok("returns to idle/listening/speaking (not stuck)", pg.evaluate("['idle','listening','speaking','complete'].includes(document.body.dataset.s)"), pg.evaluate("document.body.dataset.s"))
mode["m"]="err"
pg.evaluate("stopSpeech&&stopSpeech()"); pg.wait_for_timeout(800)
f.say("tell me a joke please",1500)
st=pg.evaluate("document.body.dataset.s"); f.ok("API error shows ERROR state, not success", st=="error", st)
f.ok("error explained in chat", pg.evaluate("/limit|rejected|failed/i.test($('log').innerText)"))
f.shot("f5_error")
pg.wait_for_timeout(6500); f.ok("error state clears after a few seconds", pg.evaluate("document.body.dataset.s")!="error", pg.evaluate("document.body.dataset.s"))
f.say("run diagnostics",3000); f.shot("f5_diag")
print(pg.evaluate("$('vb').innerText.slice(0,900)"))
f.say("close",800)
f.ok("close skill closes viewer", pg.evaluate("$('vw').hidden"))
f.done()
