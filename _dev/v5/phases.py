import sys
from playwright.sync_api import sync_playwright
w,h = int(sys.argv[1]), int(sys.argv[2])
tag = sys.argv[3]
with sync_playwright() as pw:
    b=pw.chromium.launch(args=["--allow-file-access-from-files"])
    for ph, wait in [(0,2600),(1,3200),(2,3000),(3,3600),(4,3000)]:
        ctx=b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2)
        ctx.set_extra_http_headers({"Cache-Control":"no-store"}); pg=ctx.new_page()
        errs=[]
        pg.on("pageerror", lambda e: errs.append("pageerror: "+str(e)))
        import time as _t; pg.goto("file:///workspace/work/ai-office/index.html?still=1&cb=%d" % _t.time_ns())
        pg.wait_for_timeout(900)
        pg.evaluate(f"goPhase({ph})")
        pg.wait_for_timeout(wait)
        pg.screenshot(path=f"_dev/v5/{tag}_ph{ph}.png")
        pg.close()
        for e in errs[:5]: print(e)
    b.close()
print("done")
