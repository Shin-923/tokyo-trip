# Existing screens: the live site (before the change) and the local build (after) must show the same text on every tab,
# apart from the buttons this change adds. Key goes into localStorage, never the URL.
import json, sys, re
from playwright.sync_api import sync_playwright
KEY = open(sys.argv[1], encoding="utf-8").read().strip(); errs = []; bad = 0
ADDED = ["3D 지도로 보기 (실제 건물)", "3D 지도로 도쿄 보기", "3D 지도", "야식\n4"]  # the chip renders as two lines
TABS = ["home", "plan", "map", "places", "book", "todo", "money", "talk"]
def grab(pg, base):
    out = {}
    pg.goto(base + "#home"); pg.reload(); pg.wait_for_timeout(4000)
    for t in TABS:
        pg.goto(base + "#" + t); pg.wait_for_timeout(900)
        if t == "plan": pg.click('button[data-day="2027-01-16"]'); pg.wait_for_timeout(600)
        s = pg.evaluate("document.querySelector('main, #app, body').innerText")
        for a in ADDED: s = s.replace(a, "")
        s = re.sub(r"\d+일 \d+시간 \d+분 남음|빌드 [\d/ :]+|12/\d\d \d\d:\d\d", "", s)
        out[t] = [l.strip() for l in s.split("\n") if l.strip()]
    return out
with sync_playwright() as p:
    b = p.chromium.launch(); res = {}
    for name, base in (("live", "https://shin-923.github.io/tokyo-trip/tokyo.html"), ("local", "http://localhost:8771/tokyo.html")):
        ctx = b.new_context(viewport={"width": 390, "height": 844}); ctx.add_init_script("try{localStorage.setItem('tripKey', %s)}catch(e){}" % json.dumps(KEY))
        pg = ctx.new_page()
        if name == "local": pg.on("console", lambda m: m.type in ("error", "warning") and errs.append(m.type + ": " + m.text[:200])); pg.on("pageerror", lambda e: errs.append(str(e)[:200]))
        res[name] = grab(pg, base); ctx.close()
    b.close()
for t in TABS:
    a, c = res["live"][t], res["local"][t]; same = a == c
    if not same: bad += 1; d = [x for x in c if x not in a][:4] + ["--- only live:"] + [x for x in a if x not in c][:4]
    print("PASS" if same else "FAIL", f"{t}: {len(c)} lines" + ("" if same else " | only local: " + " / ".join(d)[:300]))
print("console errors/warnings (local):", errs or 0); sys.exit(1 if bad or errs else 0)
