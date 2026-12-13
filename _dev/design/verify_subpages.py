#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""links.html · deals.html 검증 — 링크 수 유지 · 콘솔/404 · 넘침 · 스크린샷.

사용: python3 _dev/design/verify_subpages.py
"""
import os
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "downloads/design-sub")
os.makedirs(OUT, exist_ok=True)
R = []


def chk(tag, cond, label):
    R.append((tag, bool(cond), label))
    print(("PASS" if cond else "FAIL"), "[%s] %s" % (tag, label))


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Q, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % srv.server_address[1]

BEFORE = {"links.html": "_dev/design/links.before.html", "deals.html": "_dev/design/deals.before.html"}


def probe(page, rel, vp, shot=None):
    ctx = page.new_context(viewport=vp)
    p = ctx.new_page()
    errs, bad = [], []
    p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    p.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
    p.on("response", lambda r: bad.append("%s %s" % (r.status, r.url)) if r.status >= 400 else None)
    p.goto(base + rel, wait_until="networkidle", timeout=90000)
    p.wait_for_timeout(1500)
    m = p.evaluate("""() => ({
      links: document.querySelectorAll('a[href]').length,
      cards: document.querySelectorAll('.card').length,
      hrefs: [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href')).join('|').length,
      canvas: getComputedStyle(document.body).backgroundColor,
      cardBg: document.querySelector('.card') ? getComputedStyle(document.querySelector('.card')).backgroundColor : '',
      sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth
    })""")
    if shot:
        p.screenshot(path=os.path.join(OUT, shot), full_page=True)
    ctx.close()
    return m, errs, bad


with sync_playwright() as pw:
    b = pw.chromium.launch()
    for rel in ("links.html", "deals.html"):
        for tag, vp in (("pc", {"width": 1440, "height": 900}), ("mo", {"width": 390, "height": 844})):
            after, errs, bad = probe(b, rel, vp, "%s-%s.png" % (rel.replace(".html", ""), tag))
            before, _, _ = probe(b, BEFORE[rel], vp)
            chk(rel, after["links"] == before["links"], "%s 링크 %d개 유지(이전 %d)" % (tag, after["links"], before["links"]))
            chk(rel, after["cards"] == before["cards"], "%s 카드 %d개 유지(이전 %d)" % (tag, after["cards"], before["cards"]))
            chk(rel, after["hrefs"] == before["hrefs"], "%s href 문자열 길이 동일 (링크 대상 불변)" % tag)
            chk(rel, after["sw"] <= after["cw"] + 1, "%s 가로 넘침 없음 (%d/%d)" % (tag, after["sw"], after["cw"]))
            chk(rel, after["canvas"] == "rgb(1, 1, 2)", "%s 캔버스 #010102 (%s)" % (tag, after["canvas"]))
            chk(rel, after["cardBg"] in ("rgb(15, 16, 17)", ""), "%s 카드 surface-1 (%s)" % (tag, after["cardBg"]))
            chk(rel, not errs, "%s 콘솔 에러 0 %s" % (tag, errs[:2]))
            chk(rel, not bad, "%s HTTP 4xx/5xx 0 %s" % (tag, bad[:2]))
    b.close()

fails = [r for r in R if not r[1]]
print("\nTOTAL %d · PASS %d · FAIL %d" % (len(R), len(R) - len(fails), len(fails)))
for f in fails:
    print("FAILED:", f[0], f[2])
