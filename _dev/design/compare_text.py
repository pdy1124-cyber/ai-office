#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""before/after 렌더 텍스트 차이를 줄 단위로 비교한다(시계·타임스탬프는 제외).

사용: python3 _dev/design/compare_text.py _before_design.html index.html
"""
import difflib
import os
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
A, B = sys.argv[1], sys.argv[2]


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Q, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % srv.server_address[1]


def text_of(page, rel, vp):
    ctx = page.new_context(viewport=vp)
    p = ctx.new_page()
    p.goto(base + rel, wait_until="networkidle", timeout=90000)
    p.wait_for_timeout(2500)
    t = p.evaluate("() => document.body.innerText")
    ctx.close()
    return t


with sync_playwright() as pw:
    br = pw.chromium.launch()
    for tag, vp in (("pc", {"width": 1440, "height": 900}), ("mo", {"width": 390, "height": 844})):
        ta = text_of(br, A, vp).splitlines()
        tb = text_of(br, B, vp).splitlines()
        diff = [l for l in difflib.unified_diff(ta, tb, lineterm="", n=0) if l[:1] in "+-" and l[:3] not in ("+++", "---")]
        print("=== %s · 차이 %d줄 ===" % (tag, len(diff)))
        for l in diff[:25]:
            print(l[:220])
    br.close()
