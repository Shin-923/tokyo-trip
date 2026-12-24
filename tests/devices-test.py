# 3D map across device profiles and browser engines: iPhone and iPad sizes in Chromium (GPU) and in WebKit (Safari's engine), plus a desktop window.
# These are emulations on this PC, not the real devices. Key goes into localStorage, never the URL.
import json, sys
from playwright.sync_api import sync_playwright
KEY = open(sys.argv[1], encoding="utf-8").read().strip(); BASE = sys.argv[2]; bad = 0
def ok(c, m):
    global bad; bad += not c; print("PASS" if c else "FAIL", m)
FPS = "new Promise(r => { let n = 0; const t = performance.now(), f = () => { n++; performance.now() - t < 3000 ? requestAnimationFrame(f) : r(Math.round(n / 3)); }; requestAnimationFrame(f); })"
GPU = "(() => { const ps = __v.scene.primitives; let m = 0; for (let i = 0; i < ps.length; i++) m += ps.get(i).totalMemoryUsageInBytes || 0; return Math.round(m / 1048576); })()"
RUNS = [("chromium", "iPhone 14", None), ("chromium", "Pixel 7", None), ("chromium", "iPad Pro 11", None), ("chromium", "iPad Pro 11 landscape", None), ("chromium", "PC 1920x1080", {"width": 1920, "height": 1080}),
        ("webkit", "iPhone 14", None), ("webkit", "iPad Pro 11 landscape", None)]
with sync_playwright() as p:
    for eng, dev, vp in RUNS:
        tag = f"{eng} / {dev}"; errs = []
        try:
            b = getattr(p, eng).launch(headless=False, args=["--ignore-gpu-blocklist"] if eng == "chromium" else [])
            ctx = b.new_context(**(p.devices[dev] if vp is None else {"viewport": vp})); ctx.add_init_script("try{localStorage.setItem('tripKey', %s)}catch(e){}" % json.dumps(KEY))
            pg = ctx.new_page(); pg.on("console", lambda m: m.type in ("error", "warning") and errs.append(m.text[:160])); pg.on("pageerror", lambda e: errs.append(str(e)[:160]))
            pg.goto(BASE + "map3d.html?day=2027-01-16"); pg.wait_for_selector(".stop", timeout=90000)
            pg.locator(".stop").nth(1).click(); pg.wait_for_timeout(28000)  # long enough for the quality steps to settle
            w = pg.evaluate("innerWidth"); over = pg.evaluate("document.documentElement.scrollWidth > innerWidth")
            fps = pg.evaluate(FPS); gpu = pg.evaluate(GPU); q = pg.evaluate("window.__q")
            ok(pg.locator("#msg").is_hidden() and pg.locator(".cesium-widget-errorPanel").count() == 0 and not errs, f"{tag}: renders, no error message, console {errs or 0}")
            ok(fps >= 20, f"{tag}: {fps} frames/s while circling a stop, GPU {gpu} MB, width {w}, quality steps given up {q} of 4")
            ok(not over and pg.locator("#mode").is_visible() and pg.locator(".stop").first.is_visible(), f"{tag}: top bar and stop cards fit the screen")
            pg.screenshot(path=f"dev-{eng}-{dev.replace(' ', '_')}.png"); b.close()
        except Exception as e:
            ok(False, f"{tag}: {str(e)[:200]}")
sys.exit(1 if bad else 0)
