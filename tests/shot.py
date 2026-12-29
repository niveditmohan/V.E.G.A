import sys, asyncio, json
from playwright.sync_api import sync_playwright
def run(actions, w=1440, h=900, out="/tmp/claude-0/shots/a.png", pre=None):
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox","--use-gl=swiftshader","--enable-unsafe-swiftshader"])
        pg = b.new_page(viewport={"width": w, "height": h})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append("console."+m.type+": "+m.text) if m.type in ("error",) else None)
        pg.route("**/*", lambda r: r.fulfill(status=200, body="{}", content_type="application/json") if "localhost" not in r.request.url and not r.request.url.startswith("file:") and not r.request.url.startswith("data:") else r.continue_())
        if pre: pre(pg)
        pg.goto("file:///home/claude/vega/VEGA.html")
        actions(pg)
        pg.screenshot(path=out)
        b.close()
        return errs
if __name__ == "__main__":
    def a(pg):
        pg.click("#go"); pg.wait_for_timeout(3200)
    print(run(a))
