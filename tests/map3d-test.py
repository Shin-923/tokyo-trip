# 3D map page in a real (headed, GPU) browser: headless Chromium cannot compile Cesium's shaders. Key goes into localStorage, never the URL.
import json, sys
from playwright.sync_api import sync_playwright
KEY = open(sys.argv[1], encoding="utf-8").read().strip(); BASE = sys.argv[2]; errs = []; bad = 0
def ok(c, m):
    global bad; bad += not c; print("PASS" if c else "FAIL", m)
loaded = "(() => { const ps = __v.scene.primitives; let n = 0, all = true; for (let i = 0; i < ps.length; i++) { const t = ps.get(i); if (t.tilesLoaded !== undefined) { n++; all = all && t.tilesLoaded; } } return n >= 6 && all; })()"
with sync_playwright() as p:
    b = p.chromium.launch(headless=False, args=["--ignore-gpu-blocklist"])
    for name, vp in (("ipad", {"width": 1180, "height": 820}), ("phone", {"width": 390, "height": 844})):
        ctx = b.new_context(viewport=vp, has_touch=name == "phone", geolocation={"latitude": 35.6717, "longitude": 139.7650}, permissions=["geolocation"]); ctx.add_init_script("try{localStorage.setItem('tripKey', %s)}catch(e){}" % json.dumps(KEY))
        pg = ctx.new_page(); pg.on("console", lambda m: m.type in ("error", "warning") and errs.append(m.type + ": " + m.text[:200])); pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        pg.on("response", lambda r: r.status >= 400 and errs.append(f"{r.status} {r.url[:120]}"))
        pg.goto(BASE + "map3d.html?day=2027-01-16"); pg.wait_for_selector(".stop", timeout=60000)
        pg.wait_for_selector("#hint", state="visible", timeout=5000); ok("카드" in pg.locator("#hint").inner_text(), f"{name}: first visit shows how to move the map")
        ok(pg.locator(".stop").count() >= 5 and pg.locator("#msg").is_hidden(), f"{name}: day opens with {pg.locator('.stop').count()} stop cards, no error message")
        pg.locator(".stop").nth(1).click(); pg.wait_for_function(loaded, timeout=90000); pg.wait_for_timeout(2500)
        ok(pg.locator(".stop").nth(1).get_attribute("aria-pressed") == "true" and pg.locator(".cesium-widget-errorPanel").count() == 0, f"{name}: flew to a stop, all building tiles loaded, no render error")
        gpu = pg.evaluate("(() => { const ps = __v.scene.primitives; let m = 0; for (let i = 0; i < ps.length; i++) m += ps.get(i).totalMemoryUsageInBytes || 0; return Math.round(m / 1048576); })()")
        ok(gpu < 700, f"{name}: building GPU memory {gpu} MB (< 700)")
        GPUJS = "(() => { const ps = __v.scene.primitives; let m = 0; for (let i = 0; i < ps.length; i++) m += ps.get(i).totalMemoryUsageInBytes || 0; return m / 1048576; })()"
        try: pg.wait_for_function(GPUJS + " > 10", timeout=60000); ok(True, f"{name}: buildings are actually drawn around the stop ({round(pg.evaluate(GPUJS))} MB of them)")   # they arrive over the network: wait, do not sample once
        except Exception: ok(False, f"{name}: no buildings drawn around the stop within 60 s")
        h1 = pg.evaluate("__v.camera.heading"); pg.wait_for_timeout(2000); h2 = pg.evaluate("__v.camera.heading"); ok(abs(h2 - h1) > 0.03, f"{name}: camera circles the stop ({h1:.2f} -> {h2:.2f})")
        pg.screenshot(path=f"m3-{name}.png")
        pg.mouse.move(vp["width"] / 2, vp["height"] / 2); pg.mouse.wheel(0, -40); pg.wait_for_timeout(1500); h3 = pg.evaluate("__v.camera.heading"); pg.wait_for_timeout(1500); h4 = pg.evaluate("__v.camera.heading")
        ok(abs(h4 - h3) < 0.005, f"{name}: circling stops when the map is touched")
        ok(pg.locator("#info").is_visible() and "destination=" in (pg.locator("#info a").get_attribute("href") or "") and "이전 장소에서" in pg.locator("#info").inner_text(), f"{name}: stop panel shows distance from the previous stop and a directions link")
        pg.wait_for_function("window.__life && window.__life.cars > 0 && window.__life.people > 0", timeout=30000); ok(True, f"{name}: cars and people move around the stop {pg.evaluate('JSON.stringify(window.__life)')}")
        pg.click("#info button[data-fit]"); pg.wait_for_timeout(3500); hf = pg.evaluate("__v.camera.heading"); ok(min(hf, 6.2832 - hf) < 0.3 and pg.locator("#hint").is_hidden(), f"{name}: fit button turns the map back north-up ({hf:.2f}); the hint is gone after the first touch")
        pg.wait_for_function("window.__near > 0", timeout=10000); nl = pg.evaluate("__v.entities.values.filter(e => e.label && /역$|출구$/.test(e.label.text.getValue())).map(e => e.label.text.getValue())")
        ok(any(t.endswith("역") for t in nl) and any(t.endswith("출구") for t in nl), f"{name}: nearby stations and subway exits are labelled at a stop ({nl[:4]})")
        ok(pg.evaluate("__v.entities.values.filter(e => e.ellipse).length") == 1, f"{name}: the destination is marked with one orange patch")
        pg.evaluate("dispatchEvent(new Event('offline'))"); off = pg.locator("#msg").inner_text(); pg.evaluate("dispatchEvent(new Event('online'))")
        ok("끊겼습니다" in off and pg.locator("#msg").is_hidden(), f"{name}: losing the connection shows a notice, getting it back clears it")
        tops = pg.evaluate("[...document.querySelectorAll('#info .nav > *')].map(e => Math.round(e.getBoundingClientRect().top))"); card = pg.locator(".stop").nth(1).inner_text()
        ok(card.startswith("2 ·") and (name != "phone" or len(set(tops)) == 1), f"{name}: cards are numbered like the map labels; panel buttons sit in one row on the phone ({sorted(set(tops))})")
        pg.click("#info button[data-go=\"2\"]"); pg.wait_for_timeout(800); ok(pg.locator(".stop").nth(2).get_attribute("aria-pressed") == "true" and pg.locator("#info b").inner_text().startswith("3."), f"{name}: next button moves to the third stop")
        pg.click("#me"); pg.wait_for_function("__v.entities.values.some(e => e.label && e.label.text.getValue() === '내 위치')", timeout=15000); ok(pg.locator("#info").is_hidden(), f"{name}: my-location dot is drawn and the stop panel closes")
        ok("가장 가까운 일정" in pg.locator("#msg").inner_text() and " m" in pg.locator("#msg").inner_text(), f"{name}: my location names the nearest stop of the day and the distance ({pg.locator('#msg').inner_text()[:50]})")
        if name == "ipad":
            pg.click('button[data-d="2027-01-18"]'); pg.wait_for_timeout(1500); pg.locator(".stop", has_text="후지큐 하이랜드").first.click(); pg.wait_for_timeout(25000)
            g = pg.evaluate("__v.scene.globe.getHeight(Cesium.Cartographic.fromDegrees(138.7797, 35.4867))"); ok(g is not None and 700 < g < 1000, f"Fuji-Q stands on real terrain: ground {g and round(g)} m")
            fj = pg.evaluate("Cesium.sampleTerrain(__v.terrainProvider, 12, [Cesium.Cartographic.fromDegrees(138.7274, 35.3606)]).then(c => c[0].height)"); ok(fj and fj > 3500, f"Mt. Fuji summit {fj and round(fj)} m")
            pg.screenshot(path="m3-fujiq.png")
            n = pg.evaluate("window.__extra || 0"); ok(n > 1000, f"Narita and Fuji-Q block buildings drawn: {n}")
            pg.click('button[data-d="2027-01-19"]'); pg.wait_for_timeout(1500); pg.locator(".stop", has_text="나리타").first.click(); pg.wait_for_timeout(9000); pg.screenshot(path="m3-day19.png")
            ok(pg.locator(".cesium-widget-errorPanel").count() == 0, "1/19 stop view renders without error")
            pg.click('button[data-d=""]'); pg.wait_for_timeout(2500); ok(pg.locator(".stop").count() == 0, "all-days view has no stop cards")
            pg.click("#mode"); ok("모든 건물" in pg.locator("#dlg-now").inner_text() and pg.locator("#tex").is_visible(), "quality dialog shows the mode and the wall-photo switch"); pg.click("#g-x")
            pg.goto(BASE + "tokyo.html#home"); pg.wait_for_timeout(3500); ok(pg.locator('a[href="map3d.html"]').count() == 1, "home has the 3D map button")
            pg.goto(BASE + "tokyo.html#plan"); pg.wait_for_timeout(1500); pg.click('button[data-day="2027-01-16"]'); pg.wait_for_timeout(700)
            ok(pg.locator('a[href="map3d.html?day=2027-01-16"]').count() == 1, "plan tab has the 3D map button for that day")
            pg.goto(BASE + "tokyo.html#map"); pg.wait_for_timeout(1500); ok(pg.locator('a[href^="map3d.html"]').count() == 1, "map tab has the 3D map button")
        ctx.close()
    # during the trip: no day in the address, Tokyo clock says 1/17 13:00 -> opens on the 17th and marks the next stop
    ctx = b.new_context(viewport={"width": 390, "height": 844}); ctx.add_init_script("try{localStorage.setItem('tripKey', %s)}catch(e){}; Date.now = () => 1800158400000;" % json.dumps(KEY)); pg = ctx.new_page(); pg.on("console", lambda m: m.type in ("error", "warning") and errs.append(m.text))
    pg.goto(BASE + "map3d.html"); pg.wait_for_selector(".stop", timeout=60000)
    ok(pg.get_attribute("#days button[aria-pressed=true]", "data-d") == "2027-01-17" and pg.locator(".stop", has_text="다음 일정").count() == 1, "trip day: opens on today (1/17) with exactly one card marked as next")
    ctx.close()
    b.close()
print("console errors/warnings:", errs or 0); sys.exit(1 if bad or errs else 0)
