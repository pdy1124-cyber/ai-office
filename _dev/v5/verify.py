import time, json
from playwright.sync_api import sync_playwright

SIZES = [(1440,900,"desktop"),(390,844,"mobile"),(768,1024,"tablet"),(1920,1080,"wide")]
OUT = []
with sync_playwright() as pw:
    b = pw.chromium.launch(args=["--allow-file-access-from-files"])
    for w,h,name in SIZES:
        ctx = b.new_context(viewport={"width":w,"height":h}, device_scale_factor=2)
        pg = ctx.new_page()
        errs=[]; bad=[]
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.on("console", lambda m: errs.append("console:"+m.text) if m.type=="error" else None)
        pg.on("response", lambda r: bad.append(r.url) if r.status>=400 else None)
        pg.goto("file:///workspace/work/ai-office/index.html?cb=%d"%time.time_ns())
        pg.wait_for_timeout(3200)
        info = pg.evaluate("""() => ({
          scrollW: document.documentElement.scrollWidth,
          clientW: document.documentElement.clientWidth,
          heroH: document.getElementById('scene').getBoundingClientRect().height,
          stamp: (document.getElementById('stamp')||{}).textContent,
          live: (document.getElementById('liveStamp')||{}).textContent,
          appr: (document.getElementById('apprPillN')||{}).textContent,
          phase: (document.querySelector('#rail .rstep.on')||{}).textContent,
          walkers: document.querySelectorAll('.walker:not(.hidden)').length,
        })""")
        pg.screenshot(path=f"_dev/v5/final_{name}_p0.png")
        # 3상 패널
        pg.evaluate("goPhase(3)")
        pg.wait_for_timeout(3000)
        pg.screenshot(path=f"_dev/v5/final_{name}_p3.png")
        OUT.append({"size":name,"w":w,"h":h,**info,"errors":errs[:5],"bad":bad[:5]})
        ctx.close()
    b.close()
print(json.dumps(OUT, ensure_ascii=False, indent=1))
