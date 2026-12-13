#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""여러 스크롤 위치 스크린샷 — 로컬 서버를 띄워 index.html을 캡처한다.

사용: python3 _dev/design/scanshots.py <outdir> <prefix>
"""
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
out = sys.argv[1]
prefix = sys.argv[2] if len(sys.argv) > 2 else "scan"
os.makedirs(out, exist_ok=True)


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Q, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % srv.server_address[1]

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for tag, vp in (("pc", {"width": 1440, "height": 900}),
                    ("mo", {"width": 390, "height": 844})):
        ctx = b.new_context(viewport=vp)
        p = ctx.new_page()
        p.goto(base + "index.html", wait_until="networkidle", timeout=90000)
        p.wait_for_timeout(2000)
        total = p.evaluate("() => document.documentElement.scrollHeight")
        step = vp["height"] - 80
        n = 0
        y = 0
        while y < total and n < 26:
            p.evaluate("(y) => window.scrollTo(0, y)", y)
            p.wait_for_timeout(450)
            p.screenshot(path=os.path.join(out, "%s-%s-%02d.png" % (prefix, tag, n)))
            n += 1
            y += step
        print(tag, "shots", n, "total", total)
        ctx.close()
    b.close()
