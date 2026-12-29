from flow import *
f = Flow(); pg = f.pg
f.say("help me create a project that demonstrates how a small DC motor starts when I press a button", 2500)
# image search
f.say("show me pictures of a dc motor", 3500)
f.shot("f2_images")
tiles = pg.evaluate("document.querySelectorAll('#vb .tl').length")
f.ok("image tiles", tiles >= 8, str(tiles))
dups = pg.evaluate("(()=>{const s=[...document.querySelectorAll('#vb .tl img')].map(i=>i.src);return s.length-new Set(s).size})()")
f.ok("duplicates removed", dups == 0, f"dups={dups}")
ratios = pg.evaluate("[...document.querySelectorAll('#vb .tl img')].slice(0,8).map(i=>i.naturalWidth?+(i.naturalWidth/i.naturalHeight).toFixed(2):0)")
f.ok("aspect ratios preserved (varied)", len(set(ratios)) > 2, str(ratios))
# open lightbox on 2nd tile
pg.click("#vb .leadf .expand"); pg.wait_for_timeout(900); f.shot("f2_lightbox")
f.ok("lightbox open", pg.evaluate("!document.getElementById('lbx').hidden"))
pg.keyboard.press("ArrowRight"); pg.wait_for_timeout(400)
pg.keyboard.press("Escape"); pg.wait_for_timeout(700)
f.ok("lightbox closed by Esc", pg.evaluate("document.getElementById('lbx').hidden"))
f.ok("viewer still open after lightbox Esc", pg.evaluate("!document.getElementById('vw').hidden"))
# multi-select compare
for i in (1,2,4):
    pg.evaluate("i=>document.querySelectorAll('#vb .tl')[i].querySelector('input').click()", i)
pg.click("#im_cmp"); pg.wait_for_timeout(700); f.shot("f2_compare")
f.ok("compare overlay", pg.evaluate("!!document.querySelector('#vb .cmpg')"))
pg.keyboard.press("Escape"); pg.wait_for_timeout(300)
# gallery toggle
pg.evaluate("[...document.querySelectorAll('#vb .seg button')].find(b=>/GALLERY/i.test(b.textContent)).click()"); pg.wait_for_timeout(900); f.shot("f2_gallery")
# pin
pg.evaluate("document.getElementById('im_pin')&&document.getElementById('im_pin').click()"); pg.wait_for_timeout(400)
f.ok("pinned to project", pg.evaluate("curProj.images.length")>0, str(pg.evaluate("curProj.images.length")))
# research
f.say("how does a dc motor work", 4500); f.shot("f2_research")
f.ok("research view", pg.evaluate("!!document.querySelector('#vb .rsv')"))
f.ok("diagram labelled AI-generated", pg.evaluate("/AI-GENERATED/i.test(document.querySelector('#vb .rsv').innerText)"))
f.ok("svg script stripped", pg.evaluate("!document.querySelector('#vb .rsv svg script')"))
f.ok("unverified tag present", pg.evaluate("/unverified/i.test(document.querySelector('#vb .rsv').innerText)"))
# image generation
f.say("generate an image of a motor enclosure", 3500); f.shot("f2_gen")
f.ok("gen workspace", pg.evaluate("!!document.querySelector('#vb .gw')"))
f.ok("generated label", pg.evaluate("/AI/.test(document.querySelector('#vb .gw').innerText)"))
f.done()
