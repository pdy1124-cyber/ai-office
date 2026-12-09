#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v7.1.0 로컬 검증 — 1440/390/768 렌더 · 콘솔 오류 · 가로 스크롤 · 새 섹션 확인."""
import json, os, subprocess, sys, time
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "_dev", "_verify_v710")
os.makedirs(OUT, exist_ok=True)
URL = "http://127.0.0.1:8765/index.html"

srv = subprocess.Popen([sys.executable, "-m", "http.server", "8765", "--bind", "127.0.0.1"],
                       cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
report = {"errors": [], "views": []}
try:
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, w, h in [("pc", 1440, 900), ("tablet", 768, 1024), ("mobile", 390, 844)]:
            ctx = b.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                locale="ko-KR", timezone_id="Asia/Seoul")
            pg = ctx.new_page()
            errs, fails = [], []
            pg.on("console", lambda m: errs.append(m.type + ": " + m.text[:300]) if m.type in ("error",) else None)
            pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:300]))
            pg.on("requestfailed", lambda r: fails.append(r.url.split("/")[-1] + " " + str(r.failure)))
            pg.goto(URL, wait_until="load")
            pg.wait_for_timeout(3500)
            info = pg.evaluate("""() => {
              const de = document.documentElement;
              const g = document.getElementById('grow');
              const vids = document.getElementById('ytList');
              const kpi = document.getElementById('kpiStrip');
              const lead = DATA.videos[0].title;
              return {
                title: document.title,
                scrollW: de.scrollWidth, clientW: de.clientWidth,
                bodyH: document.body.scrollHeight,
                grow: g ? {w: Math.round(g.getBoundingClientRect().width),
                           top: Math.round(g.getBoundingClientRect().top + window.scrollY),
                           cards: g.querySelectorAll('.gcard').length,
                           steps: g.querySelectorAll('.gstep').length,
                           rows: g.querySelectorAll('.gtab tbody tr').length} : null,
                ytRows: vids ? vids.children.length : -1,
                videoCount: DATA.videos.length,
                kpiCards: kpi ? kpi.children.length : -1,
                guideVer: DATA.guideVer, stamp: DATA.stamp,
                todayCount: DATA.today.length,
                lead: lead,
                overflow: [...document.querySelectorAll('body *')].filter(e=>e.getBoundingClientRect().right > de.clientWidth+2).slice(0,6).map(e=>e.tagName+'.'+e.className).slice(0,6)
              };
            }""")
            info["view"] = name
            info["consoleErrors"] = errs
            info["failedRequests"] = fails
            report["views"].append(info)
            report["errors"] += [name + " | " + e for e in errs]
            pg.screenshot(path=os.path.join(OUT, f"{name}_top.png"))
            g = pg.query_selector("#grow")
            if g:
                g.scroll_into_view_if_needed()
                pg.wait_for_timeout(500)
                g.screenshot(path=os.path.join(OUT, f"{name}_grow.png"))
            pg.evaluate("window.scrollTo(0,0)")
            pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(OUT, f"{name}_full.png"), full_page=True)
            ctx.close()
        b.close()
finally:
    srv.terminate()

print(json.dumps(report, ensure_ascii=False, indent=1))
open(os.path.join(OUT, "report.json"), "w").write(json.dumps(report, ensure_ascii=False, indent=1))
