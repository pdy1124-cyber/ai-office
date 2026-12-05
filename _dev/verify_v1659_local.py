#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""정본 v1.6.59 반영 로컬 검증 — 표기 통일 · 1-64(K-0·M) 표시 · 잠금 피드 재암호화 · 렌더링 0 FAIL."""
import os
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "/workspace/downloads/ai-office-1206-v1659"
os.makedirs(OUT, exist_ok=True)
PW = os.environ["AI_OFFICE_FEED_PASSWORD"]
NEW = "v1.6.59"
STALE = "지침 v1.6.57"

results = []


def chk(tag, cond, label):
    results.append((tag, bool(cond), label))
    print(("PASS" if cond else "FAIL"), "[%s] %s" % (tag, label))


class Q(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), partial(Q, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = "http://127.0.0.1:%d/" % srv.server_address[1]

with sync_playwright() as pw:
    b = pw.chromium.launch()
    for tag, vp in (("pc-1440", {"width": 1440, "height": 900}),
                    ("mobile-390", {"width": 390, "height": 844})):
        ctx = b.new_context(viewport=vp)
        p = ctx.new_page()
        errs, bad = [], []
        p.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        p.on("pageerror", lambda e: errs.append("pageerror:" + str(e)))
        p.on("response", lambda r: bad.append("%s %s" % (r.status, r.url)) if r.status >= 400 else None)
        p.goto(base + "index.html", wait_until="networkidle", timeout=90000)

        txt = p.inner_text("body")
        chk(tag, NEW in txt, "페이지에 정본 %s 표기" % NEW)
        chk(tag, STALE not in txt, "상단 지침 태그 구버전(%s) 0건" % STALE)
        chk(tag, "지침 %s" % NEW in txt, "상단 지침 태그 %s" % NEW)
        chk(tag, "12-06 08:15 정본 %s 반영" % NEW in txt, "푸터 · 12-06 08:15 정본 %s 반영" % NEW)
        chk(tag, "12-06 정본 %s 반영" % NEW in txt, "현황 · 12-06 정본 %s 반영" % NEW)
        chk(tag, "1-64" in txt and "제미나이 무료 등급 4종" in txt, "1-64 제미나이 무료 4종 표시")
        chk(tag, "gemini-3.5-transcribe" in txt and "gemini-4-hydrogen" in txt, "transcribe·hydrogen 모델명 표시")
        chk(tag, "17:00 KST" in txt, "한도 초기화 17:00 KST 표시")
        chk(tag, "K-0" in txt and "현행 공정 유지" in txt, "K-0 현행 공정 유지 표시")
        chk(tag, "업로드 링크" in txt and "동시 공유" in txt, "M 업로드 링크 동시 공유 표시")

        gv = p.evaluate("() => (window.DATA && window.DATA.guideVer) || ''")
        chk(tag, gv == NEW, "DATA.guideVer = %s (%s)" % (NEW, gv))

        hrefs = p.evaluate("() => Array.from(document.querySelectorAll('a')).map(a => a.href)")
        chk(tag, any("youtube.com/@" in h for h in hrefs), "유튜브 바로가기 링크 존재")

        # 잠금 피드
        p.fill("#lockPw", PW)
        p.press("#lockPw", "Enter")
        p.wait_for_timeout(4000)
        body = p.inner_text("#lockBody")
        chk(tag, "28건" in body, "잠금 피드 28건(정본 항목 추가)")
        chk(tag, "2026-12-06 08:15 KST" in body, "잠금 피드 갱신 시각 12-06 08:15 KST")
        chk(tag, "정본 %s" % NEW in body, "잠금 피드 제작 기준 정본 %s" % NEW)
        chk(tag, "12-06 08:15" in body, "잠금 피드 12-06 v1.6.59 공지 항목")
        chk(tag, "K-0" in body and "M 업로드" in body, "잠금 피드 K-0·M 반영")
        chk(tag, "열림" in p.inner_text("#lockState"), "잠금 해제 상태")

        sw = p.evaluate("() => document.documentElement.scrollWidth")
        cw = p.evaluate("() => document.documentElement.clientWidth")
        chk(tag, sw <= cw + 1, "가로 스크롤 없음(%d/%d)" % (sw, cw))
        errs = [e for e in errs if "favicon" not in e]
        chk(tag, not errs, "콘솔 오류 0건 (%s)" % errs[:2])
        bad = [x for x in bad if "favicon" not in x]
        chk(tag, not bad, "HTTP 4xx/5xx 0건 (%s)" % bad[:3])

        p.screenshot(path=os.path.join(OUT, "local-%s.png" % tag), full_page=False)
        ctx.close()
    b.close()
srv.shutdown()

fails = [r for r in results if not r[1]]
print("\n=== %d checks · %d FAIL ===" % (len(results), len(fails)))
sys.exit(1 if fails else 0)
