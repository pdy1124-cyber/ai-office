import sys, pathlib
from playwright.sync_api import sync_playwright
url, out, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
wait = int(sys.argv[5]) if len(sys.argv) > 5 else 900
scripts = sys.argv[6] if len(sys.argv) > 6 else ""
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--allow-file-access-from-files","--font-render-hinting=none"])
    pg = b.new_page(viewport={"width":w,"height":h}, device_scale_factor=2)
    errs = []
    pg.on("console", lambda m: errs.append(m.type + ": " + m.text) if m.type in ("error","warning") else None)
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    pg.goto(url)
    pg.wait_for_timeout(wait)
    if scripts:
        for s in scripts.split(" || "):
            pg.evaluate(s); pg.wait_for_timeout(500)
    pg.screenshot(path=out, full_page=False)
    b.close()
    for e in errs[:12]: print(e)
print("saved", out)
