#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""파일 한 개의 렌더링 지표를 JSON으로 뽑는다 — before/after 회귀 비교용.

사용: python3 _dev/design/metrics.py <html 상대경로> <출력 json>
"""
import hashlib
import json
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
rel = sys.argv[1]
outp = sys.argv[2]


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Q, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % srv.server_address[1]

res = {}
with sync_playwright() as pw:
    b = pw.chromium.launch()
    for tag, vp in (("pc", {"width": 1440, "height": 900}), ("mo", {"width": 390, "height": 844})):
        ctx = b.new_context(viewport=vp)
        p = ctx.new_page()
        errs, bad = [], []
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        p.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        p.on("response", lambda r: bad.append("%s %s" % (r.status, r.url)) if r.status >= 400 else None)
        p.goto(base + rel, wait_until="networkidle", timeout=90000)
        p.wait_for_timeout(2500)
        m = p.evaluate("""() => {
          const q = s => document.querySelectorAll(s).length;
          const txt = document.body.innerText.replace(/\\s+/g, ' ').trim();
          return {
            tools: q('#quickTools .ql'), yt: q('#quickYt .ql'), blog: q('#quickBlog .ql'), sns: q('#quickSns .ql'),
            chips: q('#chips .chip'), stations: q('.station'), walkers: q('.walker'), booth: q('.booth'),
            kpi: q('.kpi'), pcard: q('.pcard'), fstep: q('.fstep'), gxrows: q('.gx-tab tbody tr'),
            guide: q('#guideList .gcard'), stack: q('#stackList .tool'), pipe: q('#pipeFlow .pnode'),
            apprRows: q('.arow'), feedRows: q('#corpFeed .feed-row, .feed-row'),
            lockHidden: document.getElementById('lockBody').hasAttribute('hidden'),
            txtLen: txt.length,
            txtHash: txt.slice(0, 100000),
            cw: document.documentElement.clientWidth, sw: document.documentElement.scrollWidth,
            sh: document.documentElement.scrollHeight
          };
        }""")
        m["txtHash"] = hashlib.sha1(m["txtHash"].encode("utf-8")).hexdigest()
        m["errs"] = errs
        m["httpErr"] = bad
        res[tag] = m
        ctx.close()
    b.close()

json.dump(res, open(outp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for tag in res:
    d = res[tag]
    print(tag, {k: v for k, v in d.items() if k not in ("txtHash",)})
