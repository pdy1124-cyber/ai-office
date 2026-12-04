import sys, time
from playwright.sync_api import sync_playwright
w,h,tag,ph = int(sys.argv[1]),int(sys.argv[2]),sys.argv[3],int(sys.argv[4])
times=[int(x) for x in sys.argv[5].split(",")]
with sync_playwright() as pw:
    b=pw.chromium.launch(args=["--allow-file-access-from-files"])
    for t in times:
        ctx=b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2)
        pg=ctx.new_page()
        errs=[]
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file:///workspace/work/ai-office/index.html?still=1&cb=%d"%time.time_ns())
        pg.wait_for_timeout(700)
        pg.evaluate(f"goPhase({ph})")
        pg.wait_for_timeout(t)
        pg.screenshot(path=f"_dev/v5/{tag}_{t}.png")
        ctx.close()
        for e in errs[:3]: print(t, "ERR", e)
    b.close()
print("ok")
